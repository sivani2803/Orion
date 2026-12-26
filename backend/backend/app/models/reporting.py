"""DatasetComparison and GeneratedReport ORM models."""

from __future__ import annotations

from typing import Any

from sqlalchemy import JSON, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.base import TimestampMixin


class DatasetComparison(Base, TimestampMixin):
    """Saved comparative analysis between datasets, periods, categories, regions, or variables."""

    __tablename__ = "dataset_comparisons"
    __table_args__ = (
        Index("ix_comparisons_user_created", "user_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    primary_dataset_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("datasets.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    secondary_dataset_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("datasets.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    comparison_mode: Mapped[str] = mapped_column(String(40), nullable=False)
    config_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    results_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    charts_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    narrative: Mapped[str] = mapped_column(Text, nullable=False, default="")


class GeneratedReport(Base, TimestampMixin):
    """Metadata for generated downloadable PDF analytical reports."""

    __tablename__ = "generated_reports"
    __table_args__ = (
        Index("ix_reports_user_dataset", "user_id", "dataset_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    dataset_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("datasets.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    version_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("dataset_versions.id", ondelete="SET NULL"),
        nullable=True,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    narrative_style: Mapped[str] = mapped_column(String(50), nullable=False, default="business_executive")
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    filters_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    sections_included_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)

    user: Mapped["User"] = relationship("User", back_populates="generated_reports")
    dataset: Mapped["Dataset"] = relationship("Dataset", back_populates="generated_reports")
