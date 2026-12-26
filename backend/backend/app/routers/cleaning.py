"""Data cleaning and dataset versioning endpoints (/api/v1/datasets/{id}/...)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.schemas.cleaning import (
    CleaningApplyResponse,
    CleaningHistoryItem,
    CleaningPipelineRequest,
    CleaningPreviewResponse,
)
from app.schemas.dataset import DatasetVersionSchema
from app.services.cleaning_service import CleaningService
from app.services.dataset_service import DatasetService

router = APIRouter(prefix="/datasets", tags=["Data Cleaning & Versioning"])
_cleaning_service = CleaningService()
_dataset_service = DatasetService()


@router.get(
    "/{dataset_id}/clean/recommendations",
    response_model=list[dict[str, Any]],
    summary="Get automated data cleaning recommendations for a dataset",
)
def get_cleaning_recommendations(
    dataset_id: int,
    version_id: int | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    return _cleaning_service.get_recommendations(
        db, current_user, dataset_id, version_id=version_id
    )


@router.post(
    "/{dataset_id}/clean/preview",
    response_model=CleaningPreviewResponse,
    summary="Preview cleaning pipeline results without modifying stored data",
)
def preview_cleaning(
    dataset_id: int,
    payload: CleaningPipelineRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CleaningPreviewResponse:
    return _cleaning_service.preview_cleaning(db, current_user, dataset_id, payload)


@router.post(
    "/{dataset_id}/clean/apply",
    response_model=CleaningApplyResponse,
    summary="Apply cleaning pipeline and save a new immutable dataset version",
)
def apply_cleaning(
    dataset_id: int,
    payload: CleaningPipelineRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CleaningApplyResponse:
    return _cleaning_service.apply_cleaning(db, current_user, dataset_id, payload)


@router.get(
    "/{dataset_id}/versions",
    response_model=list[DatasetVersionSchema],
    summary="List all versions (original and cleaned) of a dataset",
)
def list_dataset_versions(
    dataset_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[DatasetVersionSchema]:
    return _dataset_service.get_versions(db, current_user, dataset_id)


@router.get(
    "/{dataset_id}/clean/history",
    response_model=list[CleaningHistoryItem],
    summary="Get cleaning transformation history for a dataset",
)
def list_cleaning_history(
    dataset_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[CleaningHistoryItem]:
    return _cleaning_service.get_history(db, current_user, dataset_id)
