"""AnalysisHistory, Visualization, and Insight ORM models."""

from __future__ import annotations

from typing import Any

from sqlalchemy import JSON, Boolean, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.base import TimestampMixin


class AnalysisHistory(Base, TimestampMixin):
    """Persisted record of statistical, pattern, summary, or storytelling analyses."""

    __tablename__ = "analysis_history"
    __table_args__ = (
        Index("ix_analysis_user_dataset", "user_id", "dataset_id", "created_at"),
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
    analysis_type: Mapped[str] = mapped_column(String(60), index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    parameters_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    result_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)

    dataset: Mapped["Dataset"] = relationship("Dataset", back_populates="analyses")


class Visualization(Base, TimestampMixin):
    """Saved Plotly visualization configurations and analytical explanations."""

    __tablename__ = "visualizations"
    __table_args__ = (
        Index("ix_visualizations_user_dataset", "user_id", "dataset_id", "created_at"),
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
    chart_type: Mapped[str] = mapped_column(String(60), nullable=False)
    x_axis: Mapped[str | None] = mapped_column(String(200), nullable=True)
    y_axis: Mapped[str | None] = mapped_column(String(200), nullable=True)
    aggregation: Mapped[str | None] = mapped_column(String(40), nullable=True)
    filters_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    plotly_figure_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    explanation: Mapped[str] = mapped_column(Text, nullable=False, default="")
    observations_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    is_recommended: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    dataset: Mapped["Dataset"] = relationship("Dataset", back_populates="visualizations")


class Insight(Base, TimestampMixin):
    """Structured analytical discovery backed by numerical evidence and methodology."""

    __tablename__ = "insights"
    __table_args__ = (
        Index("ix_insights_user_dataset", "user_id", "dataset_id", "created_at"),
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
    insight_type: Mapped[str] = mapped_column(String(60), index=True, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    evidence_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    methodology: Mapped[str] = mapped_column(String(255), nullable=False)
    relevant_columns_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    recommended_visualization_json: Mapped[dict[str, Any]] = mapped_column(
        JSON, nullable=False, default=dict
    )
    limitations: Mapped[str] = mapped_column(Text, nullable=False, default="")
    significance_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)

    dataset: Mapped["Dataset"] = relationship("Dataset", back_populates="insights")
