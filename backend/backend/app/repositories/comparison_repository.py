"""Repository for DatasetComparison persistence."""

from __future__ import annotations

from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.models.reporting import DatasetComparison
from app.repositories.base import BaseRepository


class ComparisonRepository(BaseRepository[DatasetComparison]):
    """Data access layer for persisted dataset and segment comparisons."""

    def __init__(self) -> None:
        super().__init__(DatasetComparison)

    def create_comparison(
        self,
        db: Session,
        *,
        user_id: int,
        primary_dataset_id: int,
        secondary_dataset_id: int | None,
        comparison_mode: str,
        config_json: dict[str, Any],
        results_json: dict[str, Any],
        charts_json: list[dict[str, Any]],
        narrative: str,
    ) -> DatasetComparison:
        comp = DatasetComparison(
            user_id=user_id,
            primary_dataset_id=primary_dataset_id,
            secondary_dataset_id=secondary_dataset_id,
            comparison_mode=comparison_mode,
            config_json=config_json,
            results_json=results_json,
            charts_json=charts_json,
            narrative=narrative,
        )
        return self.save(db, comp)

    def get_owned_comparison(
        self, db: Session, comparison_id: int, user_id: int
    ) -> DatasetComparison:
        comp = db.get(DatasetComparison, comparison_id)
        if comp is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Comparison {comparison_id} not found.",
            )
        if comp.user_id != user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to access this comparison.",
            )
        return comp

    def list_for_user(self, db: Session, user_id: int, *, limit: int = 50) -> list[DatasetComparison]:
        stmt = (
            select(DatasetComparison)
            .where(DatasetComparison.user_id == user_id)
            .order_by(desc(DatasetComparison.created_at), desc(DatasetComparison.id))
            .limit(limit)
        )
        return list(db.execute(stmt).scalars().all())
