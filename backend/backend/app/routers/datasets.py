"""Dataset management endpoints (/api/v1/datasets)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.schemas.common import MessageResponse, PaginatedResponse
from app.schemas.dataset import (
    DatasetDetailResponse,
    DatasetPreviewResponse,
    DatasetProfileResponse,
    DatasetResponse,
    DatasetUpdateRequest,
)
from app.services.dataset_service import DatasetService

router = APIRouter(prefix="/datasets", tags=["Datasets"])
_dataset_service = DatasetService()


@router.post(
    "/upload",
    response_model=DatasetDetailResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload and automatically profile a dataset (CSV, XLSX, JSON, TSV)",
)
async def upload_dataset(
    file: UploadFile = File(...),
    name: str | None = Form(default=None),
    description: str = Form(default=""),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DatasetDetailResponse:
    """Upload a dataset file, preserve the original unmodified file, and compute initial profile."""
    return await _dataset_service.upload_dataset(
        db, current_user, file, name=name, description=description
    )


@router.get(
    "",
    response_model=PaginatedResponse[DatasetResponse],
    summary="List datasets owned by the current user",
)
def list_datasets(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    search: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedResponse[DatasetResponse]:
    result = _dataset_service.list_datasets(
        db, current_user, page=page, page_size=page_size, search=search
    )
    return PaginatedResponse(**result)


@router.get(
    "/{dataset_id}",
    response_model=DatasetDetailResponse,
    summary="Get dataset metadata, versions, and column schema",
)
def get_dataset(
    dataset_id: int,
    version_id: int | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DatasetDetailResponse:
    return _dataset_service.get_dataset(db, current_user, dataset_id, version_id=version_id)


@router.patch(
    "/{dataset_id}",
    response_model=DatasetResponse,
    summary="Rename or update dataset description",
)
def update_dataset(
    dataset_id: int,
    payload: DatasetUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DatasetResponse:
    return _dataset_service.update_dataset(db, current_user, dataset_id, payload)


@router.get(
    "/{dataset_id}/profile",
    response_model=DatasetProfileResponse,
    summary="Get full dataset profile, quality score, and cleaning recommendations",
)
def get_dataset_profile(
    dataset_id: int,
    version_id: int | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DatasetProfileResponse:
    return _dataset_service.get_profile(db, current_user, dataset_id, version_id=version_id)


@router.get(
    "/{dataset_id}/preview",
    response_model=DatasetPreviewResponse,
    summary="Preview dataset rows with pagination, filtering, and sorting",
)
def preview_dataset(
    dataset_id: int,
    version_id: int | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=200),
    search: str | None = Query(default=None),
    sort_by: str | None = Query(default=None),
    sort_order: str = Query(default="asc", pattern="^(asc|desc)$"),
    filters: str | None = Query(
        default=None,
        description="Optional JSON array of {column, operator, value} filter objects.",
    ),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DatasetPreviewResponse:
    return _dataset_service.preview_dataset(
        db,
        current_user,
        dataset_id,
        version_id=version_id,
        page=page,
        page_size=page_size,
        search=search,
        sort_by=sort_by,
        sort_order=sort_order,
        filters_json=filters,
    )


@router.get(
    "/{dataset_id}/download",
    summary="Download original or processed dataset file",
)
def download_dataset(
    dataset_id: int,
    version_id: int | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FileResponse:
    file_path, download_name = _dataset_service.resolve_download_file(
        db, current_user, dataset_id, version_id=version_id
    )
    return FileResponse(path=str(file_path), filename=download_name)


@router.delete(
    "/{dataset_id}",
    response_model=MessageResponse,
    summary="Delete a dataset and all associated versions and artifacts",
)
def delete_dataset(
    dataset_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    _dataset_service.delete_dataset(db, current_user, dataset_id)
    return MessageResponse(message=f"Dataset {dataset_id} deleted successfully.")
