"""Interactive visualization generation and recommendation endpoints (/api/v1/visualizations)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.repositories.analysis_repository import AnalysisRepository
from app.schemas.visualization import (
    VisualizationGenerateRequest,
    VisualizationRecommendationsResponse,
    VisualizationResponse,
)
from app.services.dataset_service import DatasetService
from app.services.visualization_service import VisualizationService

router = APIRouter(prefix="/visualizations", tags=["Visualizations"])
_dataset_service = DatasetService()
_viz_service = VisualizationService()
_analysis_repo = AnalysisRepository()


@router.get(
    "/{dataset_id}/recommendations",
    response_model=VisualizationRecommendationsResponse,
    summary="Recommend suitable visualizations based on dataset schema and types",
)
def recommend_visualizations(
    dataset_id: int,
    version_id: int | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> VisualizationRecommendationsResponse:
    dataset, version, df = _dataset_service.load_version_dataframe(
        db, current_user, dataset_id, version_id=version_id
    )
    recs = _viz_service.recommend(df)
    return VisualizationRecommendationsResponse(
        dataset_id=dataset.id,
        version_id=version.id,
        recommendations=recs,
    )


@router.post(
    "/{dataset_id}/generate",
    response_model=VisualizationResponse,
    summary="Generate an interactive Plotly visualization with optional filters and drill-downs",
)
def generate_visualization(
    dataset_id: int,
    payload: VisualizationGenerateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> VisualizationResponse:
    dataset, version, df = _dataset_service.load_version_dataframe(
        db, current_user, dataset_id, version_id=payload.version_id
    )
    generated = _viz_service.generate(df, payload)

    saved_id = None
    created_at = None
    if payload.save_to_history:
        saved = _analysis_repo.save_visualization(
            db,
            user_id=current_user.id,
            dataset_id=dataset.id,
            version_id=version.id,
            title=generated["chart_title"],
            chart_type=generated["chart_type"],
            x_axis=payload.x_axis,
            y_axis=payload.y_axis,
            aggregation=generated["aggregation_method"],
            filters_json=generated["applied_filters"],
            plotly_figure_json=generated["plotly_figure"],
            explanation=generated["chart_explanation"],
            observations_json=generated["key_observations"],
            is_recommended=False,
        )
        saved_id = saved.id
        created_at = saved.created_at

    return VisualizationResponse(
        id=saved_id,
        dataset_id=dataset.id,
        version_id=version.id,
        created_at=created_at,
        **generated,
    )


@router.get(
    "/{dataset_id}",
    response_model=list[VisualizationResponse],
    summary="List saved visualizations for a dataset",
)
def list_saved_visualizations(
    dataset_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[VisualizationResponse]:
    _dataset_service.dataset_repo.get_owned_dataset(db, dataset_id, current_user.id)
    records = _analysis_repo.list_visualizations_for_dataset(db, current_user.id, dataset_id)
    return [
        VisualizationResponse(
            id=r.id,
            dataset_id=r.dataset_id,
            version_id=r.version_id or 0,
            chart_title=r.title,
            chart_type=r.chart_type,
            axis_labels={"x": r.x_axis or "", "y": r.y_axis or ""},
            data_series=[],
            plotly_figure=r.plotly_figure_json,
            chart_explanation=r.explanation,
            key_observations=r.observations_json,
            applied_filters=r.filters_json,
            aggregation_method=r.aggregation or "none",
            created_at=r.created_at,
        )
        for r in records
    ]
