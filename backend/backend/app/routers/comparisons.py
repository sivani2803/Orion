"""Comparative analytics endpoints (/api/v1/comparisons)."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.schemas.comparison import ComparisonRequest, ComparisonResponse
from app.services.comparison_service import ComparisonService

router = APIRouter(prefix="/comparisons", tags=["Comparative Analytics"])
_comp_service = ComparisonService()


@router.post(
    "/generate",
    response_model=ComparisonResponse,
    summary="Compare datasets, time periods, categories, regions, or variables",
)
def generate_comparison(
    payload: ComparisonRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ComparisonResponse:
    return _comp_service.generate_comparison(db, current_user, payload)


@router.get(
    "",
    response_model=list[ComparisonResponse],
    summary="List saved comparative analyses for the current user",
)
def list_comparisons(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ComparisonResponse]:
    items = _comp_service.comp_repo.list_for_user(db, current_user.id)
    return [
        ComparisonResponse(
            id=c.id,
            comparison_mode=c.comparison_mode,
            primary_dataset_id=c.primary_dataset_id,
            secondary_dataset_id=c.secondary_dataset_id,
            compatibility_checks=c.results_json.get("compatibility_checks", {}),
            metrics_comparison=c.results_json.get("metrics_comparison", {}),
            distribution_comparison=c.results_json.get("distribution_comparison", {}),
            rankings=c.results_json.get("rankings", []),
            charts=c.charts_json,
            narrative=c.narrative,
            used_ai=False,
            limitations=c.results_json.get("limitations", []),
            created_at=c.created_at,
        )
        for c in items
    ]
