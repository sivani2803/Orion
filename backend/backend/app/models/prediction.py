"""PredictionModel and PredictionResult ORM models."""

from __future__ import annotations

from typing import Any

from sqlalchemy import JSON, Boolean, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.base import TimestampMixin


class PredictionModel(Base, TimestampMixin):
    """Persisted metadata and evaluation results for trained ML/forecasting models."""

    __tablename__ = "prediction_models"
    __table_args__ = (
        Index("ix_pred_models_user_dataset", "user_id", "dataset_id", "created_at"),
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
    task_type: Mapped[str] = mapped_column(String(40), nullable=False)  # regression | classification | forecasting
    algorithm: Mapped[str] = mapped_column(String(80), nullable=False)
    model_name: Mapped[str] = mapped_column(String(200), nullable=False)
    target_column: Mapped[str] = mapped_column(String(200), nullable=False)
    feature_columns_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    date_column: Mapped[str | None] = mapped_column(String(200), nullable=True)
    artifact_path: Mapped[str] = mapped_column(String(500), nullable=False)
    metrics_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    comparison_results_json: Mapped[list[dict[str, Any]]] = mapped_column(
        JSON, nullable=False, default=list
    )
    feature_importance_json: Mapped[list[dict[str, Any]]] = mapped_column(
        JSON, nullable=False, default=list
    )
    performance_chart_json: Mapped[dict[str, Any]] = mapped_column(
        JSON, nullable=False, default=dict
    )
    limitations: Mapped[str] = mapped_column(Text, nullable=False, default="")
    is_recommended: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="ready")

    user: Mapped["User"] = relationship("User", back_populates="prediction_models")
    dataset: Mapped["Dataset"] = relationship("Dataset", back_populates="prediction_models")
    predictions: Mapped[list["PredictionResult"]] = relationship(
        "PredictionResult",
        back_populates="model",
        cascade="all, delete-orphan",
    )


class PredictionResult(Base, TimestampMixin):
    """Persisted inference and forecasting output records."""

    __tablename__ = "prediction_results"
    __table_args__ = (
        Index("ix_pred_results_user_model", "user_id", "model_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    model_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("prediction_models.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    dataset_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("datasets.id", ondelete="SET NULL"),
        nullable=True,
    )
    prediction_type: Mapped[str] = mapped_column(String(30), nullable=False)  # single | batch | forecast
    input_data_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    output_data_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    prediction_intervals_json: Mapped[dict[str, Any]] = mapped_column(
        JSON, nullable=False, default=dict
    )
    summary_text: Mapped[str] = mapped_column(Text, nullable=False, default="")

    model: Mapped["PredictionModel"] = relationship("PredictionModel", back_populates="predictions")
