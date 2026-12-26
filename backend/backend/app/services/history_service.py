"""Persistent user workspace and chronological analytical history service."""

from __future__ import annotations

from typing import Any

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.models.analysis import AnalysisHistory, Insight, Visualization
from app.models.conversation import Conversation
from app.models.dataset import CleaningHistory, Dataset
from app.models.prediction import PredictionModel, PredictionResult
from app.models.reporting import DatasetComparison, GeneratedReport
from app.models.user import User
from app.schemas.history import HistoryTimelineItem, WorkspaceHistoryResponse


class HistoryService:
    """Aggregates persistent workspace records strictly scoped by authenticated user."""

    def get_workspace_history(
        self,
        db: Session,
        user: User,
        *,
        dataset_id: int | None = None,
        limit: int = 30,
    ) -> WorkspaceHistoryResponse:
        ds_stmt = select(Dataset).where(Dataset.user_id == user.id)
        if dataset_id is not None:
            ds_stmt = ds_stmt.where(Dataset.id == dataset_id)
        datasets = list(db.execute(ds_stmt.order_by(desc(Dataset.created_at)).limit(limit)).scalars().all())

        clean_stmt = select(CleaningHistory).where(CleaningHistory.user_id == user.id)
        if dataset_id is not None:
            clean_stmt = clean_stmt.where(CleaningHistory.dataset_id == dataset_id)
        cleaning = list(db.execute(clean_stmt.order_by(desc(CleaningHistory.created_at)).limit(limit)).scalars().all())

        an_stmt = select(AnalysisHistory).where(AnalysisHistory.user_id == user.id)
        if dataset_id is not None:
            an_stmt = an_stmt.where(AnalysisHistory.dataset_id == dataset_id)
        analyses = list(db.execute(an_stmt.order_by(desc(AnalysisHistory.created_at)).limit(limit)).scalars().all())

        ins_stmt = select(Insight).where(Insight.user_id == user.id)
        if dataset_id is not None:
            ins_stmt = ins_stmt.where(Insight.dataset_id == dataset_id)
        insights = list(db.execute(ins_stmt.order_by(desc(Insight.created_at)).limit(limit)).scalars().all())

        viz_stmt = select(Visualization).where(Visualization.user_id == user.id)
        if dataset_id is not None:
            viz_stmt = viz_stmt.where(Visualization.dataset_id == dataset_id)
        visualizations = list(db.execute(viz_stmt.order_by(desc(Visualization.created_at)).limit(limit)).scalars().all())

        conv_stmt = select(Conversation).where(Conversation.user_id == user.id)
        if dataset_id is not None:
            conv_stmt = conv_stmt.where(Conversation.dataset_id == dataset_id)
        conversations = list(db.execute(conv_stmt.order_by(desc(Conversation.updated_at)).limit(limit)).scalars().all())

        pm_stmt = select(PredictionModel).where(PredictionModel.user_id == user.id)
        if dataset_id is not None:
            pm_stmt = pm_stmt.where(PredictionModel.dataset_id == dataset_id)
        models = list(db.execute(pm_stmt.order_by(desc(PredictionModel.created_at)).limit(limit)).scalars().all())

        pr_stmt = select(PredictionResult).where(PredictionResult.user_id == user.id)
        if dataset_id is not None:
            pr_stmt = pr_stmt.where(PredictionResult.dataset_id == dataset_id)
        predictions = list(db.execute(pr_stmt.order_by(desc(PredictionResult.created_at)).limit(limit)).scalars().all())

        cmp_stmt = select(DatasetComparison).where(DatasetComparison.user_id == user.id)
        if dataset_id is not None:
            cmp_stmt = cmp_stmt.where(
                (DatasetComparison.primary_dataset_id == dataset_id)
                | (DatasetComparison.secondary_dataset_id == dataset_id)
            )
        comparisons = list(db.execute(cmp_stmt.order_by(desc(DatasetComparison.created_at)).limit(limit)).scalars().all())

        rep_stmt = select(GeneratedReport).where(GeneratedReport.user_id == user.id)
        if dataset_id is not None:
            rep_stmt = rep_stmt.where(GeneratedReport.dataset_id == dataset_id)
        reports = list(db.execute(rep_stmt.order_by(desc(GeneratedReport.created_at)).limit(limit)).scalars().all())

        timeline: list[HistoryTimelineItem] = []
        for d in datasets:
            timeline.append(
                HistoryTimelineItem(
                    item_type="dataset_upload",
                    item_id=d.id,
                    dataset_id=d.id,
                    version_id=d.current_version_id,
                    title=f"Uploaded dataset '{d.name}'",
                    details={"rows": d.row_count, "columns": d.column_count, "quality_score": d.quality_score},
                    created_at=d.created_at,
                )
            )
        for c in cleaning:
            timeline.append(
                HistoryTimelineItem(
                    item_type="cleaning",
                    item_id=c.id,
                    dataset_id=c.dataset_id,
                    version_id=c.target_version_id,
                    title=f"Cleaned dataset #{c.dataset_id} ({len(c.operations_json)} step(s))",
                    details={"rows_before": c.rows_before, "rows_after": c.rows_after},
                    created_at=c.created_at,
                )
            )
        for a in analyses:
            timeline.append(
                HistoryTimelineItem(
                    item_type=f"analysis:{a.analysis_type}",
                    item_id=a.id,
                    dataset_id=a.dataset_id,
                    version_id=a.version_id,
                    title=a.title,
                    details={"analysis_type": a.analysis_type},
                    created_at=a.created_at,
                )
            )
        for v in visualizations:
            timeline.append(
                HistoryTimelineItem(
                    item_type="visualization",
                    item_id=v.id,
                    dataset_id=v.dataset_id,
                    version_id=v.version_id,
                    title=f"Chart: {v.title} ({v.chart_type})",
                    details={"chart_type": v.chart_type},
                    created_at=v.created_at,
                )
            )
        for cv in conversations:
            timeline.append(
                HistoryTimelineItem(
                    item_type="conversation",
                    item_id=cv.id,
                    dataset_id=cv.dataset_id,
                    version_id=cv.version_id,
                    title=f"AI Chat: {cv.title}",
                    details={},
                    created_at=cv.created_at,
                )
            )
        for m in models:
            timeline.append(
                HistoryTimelineItem(
                    item_type="prediction_model",
                    item_id=m.id,
                    dataset_id=m.dataset_id,
                    version_id=m.version_id,
                    title=f"Trained {m.model_name}",
                    details={"task_type": m.task_type, "metrics": m.metrics_json},
                    created_at=m.created_at,
                )
            )
        for cp in comparisons:
            timeline.append(
                HistoryTimelineItem(
                    item_type="comparison",
                    item_id=cp.id,
                    dataset_id=cp.primary_dataset_id,
                    title=f"Comparison ({cp.comparison_mode})",
                    details={"secondary_dataset_id": cp.secondary_dataset_id},
                    created_at=cp.created_at,
                )
            )
        for rp in reports:
            timeline.append(
                HistoryTimelineItem(
                    item_type="report",
                    item_id=rp.id,
                    dataset_id=rp.dataset_id,
                    version_id=rp.version_id,
                    title=f"PDF Report: {rp.title}",
                    details={"download_url": f"/api/v1/reports/{rp.id}/download"},
                    created_at=rp.created_at,
                )
            )

        timeline.sort(key=lambda item: item.created_at, reverse=True)

        return WorkspaceHistoryResponse(
            user_id=user.id,
            counts={
                "datasets": len(datasets),
                "cleaning_operations": len(cleaning),
                "analyses": len(analyses),
                "insights": len(insights),
                "visualizations": len(visualizations),
                "conversations": len(conversations),
                "prediction_models": len(models),
                "predictions": len(predictions),
                "comparisons": len(comparisons),
                "reports": len(reports),
            },
            timeline=timeline[:50],
            datasets=[
                {
                    "id": d.id,
                    "name": d.name,
                    "current_version_number": d.current_version_number,
                    "row_count": d.row_count,
                    "quality_score": d.quality_score,
                    "created_at": d.created_at.isoformat(),
                }
                for d in datasets
            ],
            cleaning_operations=[
                {
                    "id": c.id,
                    "dataset_id": c.dataset_id,
                    "target_version_id": c.target_version_id,
                    "operations": c.operations_json,
                    "created_at": c.created_at.isoformat(),
                }
                for c in cleaning
            ],
            analyses=[
                {
                    "id": a.id,
                    "dataset_id": a.dataset_id,
                    "version_id": a.version_id,
                    "analysis_type": a.analysis_type,
                    "title": a.title,
                    "created_at": a.created_at.isoformat(),
                }
                for a in analyses
            ],
            insights=[
                {
                    "id": i.id,
                    "dataset_id": i.dataset_id,
                    "version_id": i.version_id,
                    "title": i.title,
                    "insight_type": i.insight_type,
                    "significance_score": i.significance_score,
                    "created_at": i.created_at.isoformat(),
                }
                for i in insights
            ],
            visualizations=[
                {
                    "id": v.id,
                    "dataset_id": v.dataset_id,
                    "version_id": v.version_id,
                    "title": v.title,
                    "chart_type": v.chart_type,
                    "created_at": v.created_at.isoformat(),
                }
                for v in visualizations
            ],
            conversations=[
                {
                    "id": cv.id,
                    "dataset_id": cv.dataset_id,
                    "title": cv.title,
                    "created_at": cv.created_at.isoformat(),
                }
                for cv in conversations
            ],
            prediction_models=[
                {
                    "id": m.id,
                    "dataset_id": m.dataset_id,
                    "task_type": m.task_type,
                    "algorithm": m.algorithm,
                    "target_column": m.target_column,
                    "metrics": m.metrics_json,
                    "created_at": m.created_at.isoformat(),
                }
                for m in models
            ],
            predictions=[
                {
                    "id": p.id,
                    "model_id": p.model_id,
                    "prediction_type": p.prediction_type,
                    "summary": p.summary_text,
                    "created_at": p.created_at.isoformat(),
                }
                for p in predictions
            ],
            comparisons=[
                {
                    "id": cp.id,
                    "comparison_mode": cp.comparison_mode,
                    "primary_dataset_id": cp.primary_dataset_id,
                    "secondary_dataset_id": cp.secondary_dataset_id,
                    "created_at": cp.created_at.isoformat(),
                }
                for cp in comparisons
            ],
            reports=[
                {
                    "id": r.id,
                    "dataset_id": r.dataset_id,
                    "title": r.title,
                    "download_url": f"/api/v1/reports/{r.id}/download",
                    "created_at": r.created_at.isoformat(),
                }
                for r in reports
            ],
        )
