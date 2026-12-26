"""Automated analytics, pattern discovery, and executive summary endpoints (/api/v1/analytics)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.repositories.analysis_repository import AnalysisRepository
from app.schemas.analytics import (
    AnomalyResponse,
    CorrelationResponse,
    ExecutiveSummaryResponse,
    InsightItem,
    InsightsResponse,
    StatisticsResponse,
    TrendResponse,
)
from app.schemas.common import JobStatusResponse
from app.services.anomaly_service import AnomalyService
from app.services.correlation_service import CorrelationService
from app.services.dataset_service import DatasetService
from app.services.insight_service import InsightService
from app.services.statistics_service import StatisticsService
from app.services.summary_service import SummaryService
from app.services.trend_service import TrendService
from app.utils.job_manager import job_manager

router = APIRouter(prefix="/analytics", tags=["Analytics & Pattern Discovery"])

_dataset_service = DatasetService()
_analysis_repo = AnalysisRepository()
_stats_service = StatisticsService()
_corr_service = CorrelationService()
_anomaly_service = AnomalyService()
_trend_service = TrendService()
_insight_service = InsightService(
    _stats_service, _corr_service, _anomaly_service, _trend_service
)
_summary_service = SummaryService(
    _stats_service, _corr_service, _anomaly_service, _trend_service, _insight_service
)


@router.get(
    "/{dataset_id}/summary",
    response_model=ExecutiveSummaryResponse,
    summary="Generate automated executive summary for a dataset",
)
def get_executive_summary(
    dataset_id: int,
    version_id: int | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ExecutiveSummaryResponse:
    dataset, version, df = _dataset_service.load_version_dataframe(
        db, current_user, dataset_id, version_id=version_id
    )
    summary = _summary_service.build_executive_summary(dataset=dataset, version=version, df=df)
    _analysis_repo.record_analysis(
        db,
        user_id=current_user.id,
        dataset_id=dataset.id,
        version_id=version.id,
        analysis_type="summary",
        title=f"Executive Summary — {dataset.name} (v{version.version_number})",
        parameters_json={"version_id": version.id},
        result_json=summary,
    )
    return ExecutiveSummaryResponse(**summary)


@router.get(
    "/{dataset_id}/statistics",
    response_model=StatisticsResponse,
    summary="Compute descriptive statistics, cross-tabulations, and hypothesis tests",
)
def get_statistics(
    dataset_id: int,
    version_id: int | None = Query(default=None),
    group_by: str | None = Query(default=None),
    metric: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> StatisticsResponse:
    dataset, version, df = _dataset_service.load_version_dataframe(
        db, current_user, dataset_id, version_id=version_id
    )
    result = _stats_service.analyze(df, group_by=group_by, metric=metric)
    _analysis_repo.record_analysis(
        db,
        user_id=current_user.id,
        dataset_id=dataset.id,
        version_id=version.id,
        analysis_type="statistics",
        title=f"Statistical Analysis — {dataset.name} (v{version.version_number})",
        parameters_json={"group_by": group_by, "metric": metric},
        result_json=result,
    )
    return StatisticsResponse(
        dataset_id=dataset.id,
        version_id=version.id,
        version_number=version.version_number,
        **result,
    )


@router.get(
    "/{dataset_id}/correlations",
    response_model=CorrelationResponse,
    summary="Compute Pearson and Spearman correlation matrices and interpretations",
)
def get_correlations(
    dataset_id: int,
    version_id: int | None = Query(default=None),
    include_identifiers: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CorrelationResponse:
    dataset, version, df = _dataset_service.load_version_dataframe(
        db, current_user, dataset_id, version_id=version_id
    )
    result = _corr_service.analyze(df, include_identifiers=include_identifiers)
    _analysis_repo.record_analysis(
        db,
        user_id=current_user.id,
        dataset_id=dataset.id,
        version_id=version.id,
        analysis_type="correlations",
        title=f"Correlation Analysis — {dataset.name} (v{version.version_number})",
        parameters_json={"include_identifiers": include_identifiers},
        result_json=result,
    )
    return CorrelationResponse(
        dataset_id=dataset.id,
        version_id=version.id,
        version_number=version.version_number,
        **result,
    )


@router.get(
    "/{dataset_id}/anomalies",
    response_model=AnomalyResponse,
    summary="Detect anomalies using IQR, Z-score, and Isolation Forest",
)
def get_anomalies(
    dataset_id: int,
    version_id: int | None = Query(default=None),
    max_examples: int = Query(default=15, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AnomalyResponse:
    dataset, version, df = _dataset_service.load_version_dataframe(
        db, current_user, dataset_id, version_id=version_id
    )
    result = _anomaly_service.detect(df, max_examples=max_examples)
    _analysis_repo.record_analysis(
        db,
        user_id=current_user.id,
        dataset_id=dataset.id,
        version_id=version.id,
        analysis_type="anomalies",
        title=f"Anomaly Detection — {dataset.name} (v{version.version_number})",
        parameters_json={"max_examples": max_examples},
        result_json=result,
    )
    return AnomalyResponse(
        dataset_id=dataset.id,
        version_id=version.id,
        version_number=version.version_number,
        **result,
    )


@router.get(
    "/{dataset_id}/trends",
    response_model=TrendResponse,
    summary="Analyze temporal trends, growth rates, and seasonality",
)
def get_trends(
    dataset_id: int,
    version_id: int | None = Query(default=None),
    date_column: str | None = Query(default=None),
    metric_column: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TrendResponse:
    dataset, version, df = _dataset_service.load_version_dataframe(
        db, current_user, dataset_id, version_id=version_id
    )
    result = _trend_service.analyze(df, date_column=date_column, metric_column=metric_column)
    _analysis_repo.record_analysis(
        db,
        user_id=current_user.id,
        dataset_id=dataset.id,
        version_id=version.id,
        analysis_type="trends",
        title=f"Trend Analysis — {dataset.name} (v{version.version_number})",
        parameters_json={"date_column": date_column, "metric_column": metric_column},
        result_json=result,
    )
    return TrendResponse(
        dataset_id=dataset.id,
        version_id=version.id,
        version_number=version.version_number,
        **result,
    )


@router.get(
    "/{dataset_id}/insights",
    response_model=InsightsResponse,
    summary="Discover and persist evidence-backed analytical insights",
)
def get_insights(
    dataset_id: int,
    version_id: int | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> InsightsResponse:
    dataset, version, df = _dataset_service.load_version_dataframe(
        db, current_user, dataset_id, version_id=version_id
    )
    discovered = _insight_service.discover_insights(df)
    saved = _analysis_repo.replace_insights_for_version(
        db,
        user_id=current_user.id,
        dataset_id=dataset.id,
        version_id=version.id,
        insights_payload=discovered,
    )
    items = [
        InsightItem(
            id=obj.id,
            title=obj.title,
            insight_type=obj.insight_type,
            description=obj.description,
            evidence=obj.evidence_json,
            methodology=obj.methodology,
            relevant_columns=obj.relevant_columns_json,
            recommended_visualization=obj.recommended_visualization_json,
            limitations=obj.limitations,
            significance_score=obj.significance_score,
        )
        for obj in saved
    ]
    _analysis_repo.record_analysis(
        db,
        user_id=current_user.id,
        dataset_id=dataset.id,
        version_id=version.id,
        analysis_type="insights",
        title=f"Pattern Discovery — {dataset.name} (v{version.version_number})",
        parameters_json={"version_id": version.id},
        result_json={"total_insights": len(items)},
    )
    return InsightsResponse(
        dataset_id=dataset.id,
        version_id=version.id,
        version_number=version.version_number,
        total_insights=len(items),
        insights=items,
    )


@router.post(
    "/{dataset_id}/jobs/insights",
    response_model=JobStatusResponse,
    summary="Run full pattern discovery asynchronously in the background",
)
def launch_async_insights(
    dataset_id: int,
    version_id: int | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JobStatusResponse:
    dataset, version, df = _dataset_service.load_version_dataframe(
        db, current_user, dataset_id, version_id=version_id
    )
    record = job_manager.submit(
        current_user.id,
        "pattern_discovery",
        _insight_service.discover_insights,
        df,
    )
    return JobStatusResponse(
        job_id=record.job_id,
        job_type=record.job_type,
        status=record.status,
        created_at=record.created_at,
        started_at=record.started_at,
        completed_at=record.completed_at,
        result=record.result,
        error=record.error,
    )
