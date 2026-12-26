"""Repository for Dataset, DatasetVersion, DatasetColumn, and CleaningHistory."""

from __future__ import annotations

from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session, joinedload

from app.models.dataset import CleaningHistory, Dataset, DatasetColumn, DatasetVersion
from app.repositories.base import BaseRepository


class DatasetRepository(BaseRepository[Dataset]):
    """Data access layer with strict user ownership enforcement."""

    def __init__(self) -> None:
        super().__init__(Dataset)

    def get_owned_dataset(self, db: Session, dataset_id: int, user_id: int) -> Dataset:
        stmt = (
            select(Dataset)
            .options(joinedload(Dataset.versions))
            .where(Dataset.id == dataset_id)
        )
        dataset = db.execute(stmt).unique().scalar_one_or_none()
        if dataset is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Dataset {dataset_id} not found.",
            )
        if dataset.user_id != user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to access this dataset.",
            )
        return dataset

    def list_for_user(
        self,
        db: Session,
        user_id: int,
        *,
        page: int = 1,
        page_size: int = 20,
        search: str | None = None,
    ) -> tuple[list[Dataset], int]:
        filters = [Dataset.user_id == user_id]
        if search and search.strip():
            term = f"%{search.strip().lower()}%"
            filters.append(func.lower(Dataset.name).like(term))

        total_stmt = select(func.count(Dataset.id)).where(*filters)
        total = db.execute(total_stmt).scalar_one()

        stmt = (
            select(Dataset)
            .where(*filters)
            .order_by(desc(Dataset.updated_at), desc(Dataset.id))
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        items = list(db.execute(stmt).scalars().all())
        return items, int(total)

    def get_version(
        self,
        db: Session,
        dataset: Dataset,
        version_id: int | None = None,
    ) -> DatasetVersion:
        target_id = version_id or dataset.current_version_id
        if target_id is not None:
            stmt = (
                select(DatasetVersion)
                .options(joinedload(DatasetVersion.columns))
                .where(
                    DatasetVersion.id == target_id,
                    DatasetVersion.dataset_id == dataset.id,
                )
            )
            version = db.execute(stmt).unique().scalar_one_or_none()
            if version is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Version {target_id} not found for dataset {dataset.id}.",
                )
            return version

        stmt = (
            select(DatasetVersion)
            .options(joinedload(DatasetVersion.columns))
            .where(DatasetVersion.dataset_id == dataset.id)
            .order_by(desc(DatasetVersion.version_number))
            .limit(1)
        )
        version = db.execute(stmt).unique().scalar_one_or_none()
        if version is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No versions exist for this dataset.",
            )
        return version

    def get_next_version_number(self, db: Session, dataset_id: int) -> int:
        stmt = select(func.max(DatasetVersion.version_number)).where(
            DatasetVersion.dataset_id == dataset_id
        )
        max_ver = db.execute(stmt).scalar_one_or_none()
        return int(max_ver or 0) + 1

    def create_version_with_columns(
        self,
        db: Session,
        *,
        dataset: Dataset,
        version_number: int,
        file_path: str,
        file_format: str,
        row_count: int,
        column_count: int,
        quality_score: float,
        is_original: bool,
        summary_note: str,
        profile_json: dict[str, Any],
        column_records: list[dict[str, Any]],
    ) -> DatasetVersion:
        version = DatasetVersion(
            dataset_id=dataset.id,
            version_number=version_number,
            file_path=file_path,
            file_format=file_format,
            row_count=row_count,
            column_count=column_count,
            quality_score=quality_score,
            is_original=is_original,
            summary_note=summary_note,
            profile_json=profile_json,
        )
        db.add(version)
        db.flush()

        for col_data in column_records:
            col_obj = DatasetColumn(
                dataset_id=dataset.id,
                version_id=version.id,
                **col_data,
            )
            db.add(col_obj)

        dataset.current_version_id = version.id
        dataset.current_version_number = version.version_number
        dataset.row_count = row_count
        dataset.column_count = column_count
        dataset.quality_score = quality_score
        db.add(dataset)
        db.commit()
        db.refresh(version)
        return self.get_version(db, dataset, version.id)

    def list_versions(self, db: Session, dataset_id: int) -> list[DatasetVersion]:
        stmt = (
            select(DatasetVersion)
            .where(DatasetVersion.dataset_id == dataset_id)
            .order_by(DatasetVersion.version_number)
        )
        return list(db.execute(stmt).scalars().all())

    def record_cleaning_history(
        self,
        db: Session,
        *,
        user_id: int,
        dataset_id: int,
        source_version_id: int | None,
        target_version_id: int | None,
        operations_json: list[dict[str, Any]],
        rows_before: int,
        rows_after: int,
        columns_before: int,
        columns_after: int,
        changes_summary_json: dict[str, Any],
    ) -> CleaningHistory:
        record = CleaningHistory(
            user_id=user_id,
            dataset_id=dataset_id,
            source_version_id=source_version_id,
            target_version_id=target_version_id,
            operations_json=operations_json,
            rows_before=rows_before,
            rows_after=rows_after,
            columns_before=columns_before,
            columns_after=columns_after,
            changes_summary_json=changes_summary_json,
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        return record

    def list_cleaning_history(self, db: Session, dataset_id: int) -> list[CleaningHistory]:
        stmt = (
            select(CleaningHistory)
            .where(CleaningHistory.dataset_id == dataset_id)
            .order_by(desc(CleaningHistory.created_at), desc(CleaningHistory.id))
        )
        return list(db.execute(stmt).scalars().all())
