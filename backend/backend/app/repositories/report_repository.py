"""Repository for GeneratedReport persistence."""

from __future__ import annotations

from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.models.reporting import GeneratedReport
from app.repositories.base import BaseRepository


class ReportRepository(BaseRepository[GeneratedReport]):
    """Data access layer for user-owned PDF analytical reports."""

    def __init__(self) -> None:
        super().__init__(GeneratedReport)

    def create_report(
        self,
        db: Session,
        *,
        user_id: int,
        dataset_id: int,
        version_id: int | None,
        title: str,
        narrative_style: str,
        file_path: str,
        file_size_bytes: int,
        filters_json: dict[str, Any],
        sections_included_json: list[str],
    ) -> GeneratedReport:
        report = GeneratedReport(
            user_id=user_id,
            dataset_id=dataset_id,
            version_id=version_id,
            title=title,
            narrative_style=narrative_style,
            file_path=file_path,
            file_size_bytes=file_size_bytes,
            filters_json=filters_json,
            sections_included_json=sections_included_json,
        )
        return self.save(db, report)

    def get_owned_report(
        self, db: Session, report_id: int, user_id: int
    ) -> GeneratedReport:
        report = db.get(GeneratedReport, report_id)
        if report is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Report {report_id} not found.",
            )
        if report.user_id != user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to access this report.",
            )
        return report

    def list_for_user(
        self, db: Session, user_id: int, *, dataset_id: int | None = None
    ) -> list[GeneratedReport]:
        stmt = select(GeneratedReport).where(GeneratedReport.user_id == user_id)
        if dataset_id is not None:
            stmt = stmt.where(GeneratedReport.dataset_id == dataset_id)
        stmt = stmt.order_by(desc(GeneratedReport.created_at), desc(GeneratedReport.id))
        return list(db.execute(stmt).scalars().all())
