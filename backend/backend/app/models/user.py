"""User and UserPreference ORM models."""

from __future__ import annotations

from typing import Any

from sqlalchemy import JSON, Boolean, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.base import TimestampMixin


class User(Base, TimestampMixin):
    """Registered ORION platform user."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    username: Mapped[str] = mapped_column(String(80), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(150), nullable=False, default="")
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(40), nullable=False, default="user")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    preferences: Mapped["UserPreference | None"] = relationship(
        "UserPreference",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )
    datasets: Mapped[list["Dataset"]] = relationship(
        "Dataset",
        back_populates="owner",
        cascade="all, delete-orphan",
    )
    conversations: Mapped[list["Conversation"]] = relationship(
        "Conversation",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    prediction_models: Mapped[list["PredictionModel"]] = relationship(
        "PredictionModel",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    generated_reports: Mapped[list["GeneratedReport"]] = relationship(
        "GeneratedReport",
        back_populates="user",
        cascade="all, delete-orphan",
    )


class UserPreference(Base, TimestampMixin):
    """User-level preferences for narrative style, chart defaults, and AI settings."""

    __tablename__ = "user_preferences"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        index=True,
        nullable=False,
    )
    default_narrative_style: Mapped[str] = mapped_column(
        String(50), nullable=False, default="business_executive"
    )
    default_detail_level: Mapped[str] = mapped_column(
        String(30), nullable=False, default="standard"
    )
    preferred_chart_theme: Mapped[str] = mapped_column(
        String(50), nullable=False, default="orion_indigo"
    )
    allow_ai_sample_rows: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    default_forecast_horizon: Mapped[int] = mapped_column(Integer, nullable=False, default=6)
    preferences_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)

    user: Mapped["User"] = relationship("User", back_populates="preferences")
