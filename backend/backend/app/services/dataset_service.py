"""Dataset management service: upload, profiling, preview, filtering, download, delete."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import pandas as pd
from fastapi import HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.dataset import Dataset, DatasetVersion
from app.models.user import User
from app.repositories.dataset_repository import DatasetRepository
from app.schemas.dataset import (
    DatasetColumnSchema,
    DatasetDetailResponse,
    DatasetPreviewResponse,
    DatasetProfileResponse,
    DatasetResponse,
    DatasetUpdateRequest,
    DatasetVersionSchema,
    PreviewFilterCondition,
    QualityScoreBreakdown,
)
from app.services.profiling_service import ProfilingService
from app.utils.dataframe_utils import dataframe_to_records
from app.utils.file_utils import (
    load_dataframe_from_path,
    read_and_validate_upload,
    save_uploaded_bytes,
    validate_dataframe_limits,
)
from app.utils.security import safe_resolve_path


class DatasetService:
    """Handles dataset lifecycle operations with strict user isolation."""

    def __init__(
        self,
        dataset_repo: DatasetRepository | None = None,
        profiling_service: ProfilingService | None = None,
    ) -> None:
        self.dataset_repo = dataset_repo or DatasetRepository()
        self.profiling_service = profiling_service or ProfilingService()

    async def upload_dataset(
        self,
        db: Session,
        user: User,
        file: UploadFile,
        *,
        name: str | None = None,
        description: str = "",
    ) -> DatasetDetailResponse:
        content, safe_name, file_format = await read_and_validate_upload(file)
        saved_path = save_uploaded_bytes(content, user.id, safe_name)

        try:
            df = load_dataframe_from_path(saved_path, file_format)
            validate_dataframe_limits(df)
        except Exception:
            if saved_path.exists():
                saved_path.unlink(missing_ok=True)
            raise

        profiled = self.profiling_service.profile_dataframe(df)
        dataset_name = (name or Path(safe_name).stem).strip()[:200] or "Untitled Dataset"

        dataset = Dataset(
            user_id=user.id,
            name=dataset_name,
            description=description.strip(),
            original_filename=safe_name,
            file_format=file_format,
            file_size_bytes=len(content),
            original_file_path=str(saved_path),
            row_count=int(df.shape[0]),
            column_count=int(df.shape[1]),
            quality_score=float(profiled["quality_score"]),
        )
        db.add(dataset)
        db.flush()

        version = self.dataset_repo.create_version_with_columns(
            db,
            dataset=dataset,
            version_number=1,
            file_path=str(saved_path),
            file_format=file_format,
            row_count=int(df.shape[0]),
            column_count=int(df.shape[1]),
            quality_score=float(profiled["quality_score"]),
            is_original=True,
            summary_note="Original uploaded dataset",
            profile_json=profiled["profile_summary"],
            column_records=profiled["column_records"],
        )

        refreshed = self.dataset_repo.get_owned_dataset(db, dataset.id, user.id)
        return DatasetDetailResponse(
            **DatasetResponse.model_validate(refreshed).model_dump(),
            versions=[DatasetVersionSchema.model_validate(v) for v in refreshed.versions],
            columns=[DatasetColumnSchema.model_validate(c) for c in version.columns],
        )

    def list_datasets(
        self,
        db: Session,
        user: User,
        *,
        page: int = 1,
        page_size: int = 20,
        search: str | None = None,
    ) -> dict[str, Any]:
        items, total = self.dataset_repo.list_for_user(
            db, user.id, page=page, page_size=page_size, search=search
        )
        total_pages = max(1, math.ceil(total / page_size)) if total > 0 else 1
        return {
            "items": [DatasetResponse.model_validate(d) for d in items],
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": total_pages,
        }

    def get_dataset(
        self, db: Session, user: User, dataset_id: int, version_id: int | None = None
    ) -> DatasetDetailResponse:
        dataset = self.dataset_repo.get_owned_dataset(db, dataset_id, user.id)
        version = self.dataset_repo.get_version(db, dataset, version_id)
        return DatasetDetailResponse(
            **DatasetResponse.model_validate(dataset).model_dump(),
            versions=[DatasetVersionSchema.model_validate(v) for v in dataset.versions],
            columns=[DatasetColumnSchema.model_validate(c) for c in version.columns],
        )

    def update_dataset(
        self,
        db: Session,
        user: User,
        dataset_id: int,
        payload: DatasetUpdateRequest,
    ) -> DatasetResponse:
        dataset = self.dataset_repo.get_owned_dataset(db, dataset_id, user.id)
        if payload.name is not None:
            dataset.name = payload.name.strip()
        if payload.description is not None:
            dataset.description = payload.description.strip()
        saved = self.dataset_repo.save(db, dataset)
        return DatasetResponse.model_validate(saved)

    def get_profile(
        self,
        db: Session,
        user: User,
        dataset_id: int,
        version_id: int | None = None,
    ) -> DatasetProfileResponse:
        dataset = self.dataset_repo.get_owned_dataset(db, dataset_id, user.id)
        version = self.dataset_repo.get_version(db, dataset, version_id)
        profile = version.profile_json or {}

        return DatasetProfileResponse(
            dataset_id=dataset.id,
            dataset_name=dataset.name,
            version_id=version.id,
            version_number=version.version_number,
            is_original=version.is_original,
            dimensions=profile.get(
                "dimensions",
                {
                    "rows": version.row_count,
                    "columns": version.column_count,
                    "total_cells": version.row_count * version.column_count,
                },
            ),
            column_type_summary=profile.get("column_type_summary", {}),
            duplicate_records=profile.get("duplicate_records", {}),
            missing_summary=profile.get("missing_summary", {}),
            identifier_columns=profile.get("identifier_columns", []),
            quality_assessment=QualityScoreBreakdown(**profile["quality_assessment"]),
            columns=[DatasetColumnSchema.model_validate(c) for c in version.columns],
            descriptive_statistics=profile.get("descriptive_statistics", {}),
            cleaning_recommendations=profile.get("cleaning_recommendations", []),
        )

    def preview_dataset(
        self,
        db: Session,
        user: User,
        dataset_id: int,
        *,
        version_id: int | None = None,
        page: int = 1,
        page_size: int = 25,
        search: str | None = None,
        sort_by: str | None = None,
        sort_order: str = "asc",
        filters_json: str | None = None,
    ) -> DatasetPreviewResponse:
        dataset = self.dataset_repo.get_owned_dataset(db, dataset_id, user.id)
        version = self.dataset_repo.get_version(db, dataset, version_id)
        df = load_dataframe_from_path(version.file_path, version.file_format)
        total_rows = int(len(df))

        if filters_json:
            df = self._apply_preview_filters(df, filters_json)

        if search and search.strip():
            term = search.strip().lower()
            str_df = df.astype(str).apply(lambda col: col.str.lower().str.contains(term, na=False, regex=False))
            df = df[str_df.any(axis=1)]

        if sort_by:
            if sort_by not in df.columns:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Cannot sort by unknown column '{sort_by}'.",
                )
            ascending = sort_order.lower() != "desc"
            df = df.sort_values(by=sort_by, ascending=ascending, na_position="last")

        filtered_rows = int(len(df))
        total_pages = max(1, math.ceil(filtered_rows / page_size)) if filtered_rows > 0 else 1
        start = (page - 1) * page_size
        end = start + page_size
        page_df = df.iloc[start:end]

        return DatasetPreviewResponse(
            dataset_id=dataset.id,
            version_id=version.id,
            version_number=version.version_number,
            columns=list(df.columns),
            rows=dataframe_to_records(page_df),
            total_rows=total_rows,
            filtered_rows=filtered_rows,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
        )

    def get_versions(self, db: Session, user: User, dataset_id: int) -> list[DatasetVersionSchema]:
        self.dataset_repo.get_owned_dataset(db, dataset_id, user.id)
        versions = self.dataset_repo.list_versions(db, dataset_id)
        return [DatasetVersionSchema.model_validate(v) for v in versions]

    def load_version_dataframe(
        self,
        db: Session,
        user: User,
        dataset_id: int,
        version_id: int | None = None,
    ) -> tuple[Dataset, DatasetVersion, pd.DataFrame]:
        dataset = self.dataset_repo.get_owned_dataset(db, dataset_id, user.id)
        version = self.dataset_repo.get_version(db, dataset, version_id)
        df = load_dataframe_from_path(version.file_path, version.file_format)
        return dataset, version, df

    def resolve_download_file(
        self,
        db: Session,
        user: User,
        dataset_id: int,
        version_id: int | None = None,
    ) -> tuple[Path, str]:
        settings = get_settings()
        dataset = self.dataset_repo.get_owned_dataset(db, dataset_id, user.id)
        version = self.dataset_repo.get_version(db, dataset, version_id)
        base_dir = settings.upload_dir if version.is_original else settings.processed_dir
        path = safe_resolve_path(base_dir, version.file_path)
        if not path.exists():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Dataset file could not be found on disk.",
            )
        download_name = f"{dataset.name.replace(' ', '_')}_v{version.version_number}.{version.file_format}"
        return path, download_name

    def delete_dataset(self, db: Session, user: User, dataset_id: int) -> None:
        settings = get_settings()
        dataset = self.dataset_repo.get_owned_dataset(db, dataset_id, user.id)
        file_paths = [
            (settings.upload_dir if v.is_original else settings.processed_dir, v.file_path)
            for v in dataset.versions
        ]
        self.dataset_repo.delete(db, dataset)

        for base_dir, raw_path in file_paths:
            try:
                resolved = safe_resolve_path(base_dir, raw_path)
                if resolved.exists():
                    resolved.unlink(missing_ok=True)
            except Exception:
                pass

    def _apply_preview_filters(self, df: pd.DataFrame, filters_json: str) -> pd.DataFrame:
        try:
            raw = json.loads(filters_json)
            if isinstance(raw, dict):
                raw = [raw]
            conditions = [PreviewFilterCondition(**item) for item in raw]
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid filters JSON format: {exc}",
            ) from exc

        filtered = df.copy()
        for cond in conditions:
            if cond.column not in filtered.columns:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Filter column '{cond.column}' does not exist.",
                )
            col_series = filtered[cond.column]
            op = cond.operator.lower()
            if op == "is_null":
                filtered = filtered[col_series.isna()]
            elif op == "not_null":
                filtered = filtered[col_series.notna()]
            elif op == "contains":
                filtered = filtered[
                    col_series.astype(str).str.contains(str(cond.value or ""), case=False, na=False, regex=False)
                ]
            elif op == "in":
                vals = cond.value if isinstance(cond.value, list) else [cond.value]
                filtered = filtered[col_series.isin(vals)]
            elif op in ("eq", "ne", "gt", "gte", "lt", "lte"):
                target_val = cond.value
                if pd.api.types.is_numeric_dtype(col_series):
                    try:
                        target_val = float(target_val)
                    except (TypeError, ValueError) as exc:
                        raise HTTPException(
                            status_code=status.HTTP_400_BAD_REQUEST,
                            detail=f"Filter value '{cond.value}' must be numeric for column '{cond.column}'.",
                        ) from exc
                if op == "eq":
                    filtered = filtered[col_series == target_val]
                elif op == "ne":
                    filtered = filtered[col_series != target_val]
                elif op == "gt":
                    filtered = filtered[col_series > target_val]
                elif op == "gte":
                    filtered = filtered[col_series >= target_val]
                elif op == "lt":
                    filtered = filtered[col_series < target_val]
                elif op == "lte":
                    filtered = filtered[col_series <= target_val]
            else:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Unsupported filter operator '{cond.operator}'.",
                )
        return filtered
