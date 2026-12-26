"""Dataset, DatasetColumn, DatasetVersion, and CleaningHistory ORM models."""

from __future__ import annotations

from typing import Any

from sqlalchemy import JSON, Boolean, Float, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.base import TimestampMixin


class Dataset(Base, TimestampMixin):
    """Logical dataset uploaded and owned by a specific user."""

    __tablename__ = "datasets"
    __table_args__ = (
        Index("ix_datasets_user_created", "user_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_format: Mapped[str] = mapped_column(String(20), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    original_file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    current_version_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    current_version_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    row_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    column_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    quality_score: Mapped[float] = mapped_column(Float, nullable=False, default=100.0)

    owner: Mapped["User"] = relationship("User", back_populates="datasets")
    versions: Mapped[list["DatasetVersion"]] = relationship(
        "DatasetVersion",
        back_populates="dataset",
        cascade="all, delete-orphan",
        order_by="DatasetVersion.version_number",
    )
    columns: Mapped[list["DatasetColumn"]] = relationship(
        "DatasetColumn",
        back_populates="dataset",
        cascade="all, delete-orphan",
    )
    cleaning_history: Mapped[list["CleaningHistory"]] = relationship(
        "CleaningHistory",
        back_populates="dataset",
        cascade="all, delete-orphan",
    )
    analyses: Mapped[list["AnalysisHistory"]] = relationship(
        "AnalysisHistory",
        back_populates="dataset",
        cascade="all, delete-orphan",
    )
    visualizations: Mapped[list["Visualization"]] = relationship(
        "Visualization",
        back_populates="dataset",
        cascade="all, delete-orphan",
    )
    insights: Mapped[list["Insight"]] = relationship(
        "Insight",
        back_populates="dataset",
        cascade="all, delete-orphan",
    )
    prediction_models: Mapped[list["PredictionModel"]] = relationship(
        "PredictionModel",
        back_populates="dataset",
        cascade="all, delete-orphan",
    )
    generated_reports: Mapped[list["GeneratedReport"]] = relationship(
        "GeneratedReport",
        back_populates="dataset",
        cascade="all, delete-orphan",
    )


class DatasetVersion(Base, TimestampMixin):
    """Immutable snapshot of a dataset (v1 is original, v2+ are processed versions)."""

    __tablename__ = "dataset_versions"
    __table_args__ = (
        UniqueConstraint("dataset_id", "version_number", name="uq_dataset_version_number"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    dataset_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("datasets.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    file_format: Mapped[str] = mapped_column(String(20), nullable=False)
    row_count: Mapped[int] = mapped_column(Integer, nullable=False)
    column_count: Mapped[int] = mapped_column(Integer, nullable=False)
    quality_score: Mapped[float] = mapped_column(Float, nullable=False, default=100.0)
    is_original: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    summary_note: Mapped[str] = mapped_column(String(500), nullable=False, default="")
    profile_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)

    dataset: Mapped["Dataset"] = relationship("Dataset", back_populates="versions")
    columns: Mapped[list["DatasetColumn"]] = relationship(
        "DatasetColumn",
        back_populates="version",
        cascade="all, delete-orphan",
        order_by="DatasetColumn.position",
    )


class DatasetColumn(Base, TimestampMixin):
    """Column metadata and profiling stats per dataset version."""

    __tablename__ = "dataset_columns"
    __table_args__ = (
        UniqueConstraint("version_id", "column_name", name="uq_version_column_name"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    dataset_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("datasets.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    version_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("dataset_versions.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    column_name: Mapped[str] = mapped_column(String(200), nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    raw_dtype: Mapped[str] = mapped_column(String(60), nullable=False)
    semantic_type: Mapped[str] = mapped_column(String(30), nullable=False)
    unique_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    missing_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    missing_percentage: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    is_identifier: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    invalid_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    inconsistent_values_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    stats_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)

    dataset: Mapped["Dataset"] = relationship("Dataset", back_populates="columns")
    version: Mapped["DatasetVersion"] = relationship("DatasetVersion", back_populates="columns")


class CleaningHistory(Base, TimestampMixin):
    """Audit trail of data cleaning and preprocessing transformations."""

    __tablename__ = "cleaning_history"
    __table_args__ = (
        Index("ix_cleaning_dataset_created", "dataset_id", "created_at"),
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
    source_version_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("dataset_versions.id", ondelete="SET NULL"),
        nullable=True,
    )
    target_version_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("dataset_versions.id", ondelete="SET NULL"),
        nullable=True,
    )
    operations_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    rows_before: Mapped[int] = mapped_column(Integer, nullable=False)
    rows_after: Mapped[int] = mapped_column(Integer, nullable=False)
    columns_before: Mapped[int] = mapped_column(Integer, nullable=False)
    columns_after: Mapped[int] = mapped_column(Integer, nullable=False)
    changes_summary_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)

    dataset: Mapped["Dataset"] = relationship("Dataset", back_populates="cleaning_history")
