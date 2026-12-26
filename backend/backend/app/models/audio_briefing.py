"""AudioBriefing ORM model for ORION Voice."""

from __future__ import annotations

from sqlalchemy import Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.models.base import TimestampMixin


class AudioBriefing(Base, TimestampMixin):
    """Persisted audio briefing metadata and file reference owned by a user."""

    __tablename__ = "audio_briefings"
    __table_args__ = (
        Index("ix_audio_briefings_user_created", "user_id", "created_at"),
        Index("ix_audio_briefings_user_dataset", "user_id", "dataset_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    dataset_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("datasets.id", ondelete="CASCADE"),
        index=True,
        nullable=True,
    )
    version_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("dataset_versions.id", ondelete="SET NULL"),
        nullable=True,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    briefing_type: Mapped[str] = mapped_column(String(50), nullable=False, default="executive_briefing")
    narrative_style: Mapped[str] = mapped_column(String(50), nullable=False, default="business_executive")
    language: Mapped[str] = mapped_column(String(32), nullable=False, default="en-US")
    voice_id: Mapped[str] = mapped_column(String(120), nullable=False, default="browser-default")
    voice_name: Mapped[str] = mapped_column(String(120), nullable=False, default="Browser Default")
    provider: Mapped[str] = mapped_column(String(40), nullable=False, default="browser")
    speed: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    duration_seconds: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    file_path: Mapped[str] = mapped_column(String(500), nullable=False, default="")
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    mime_type: Mapped[str] = mapped_column(String(64), nullable=False, default="audio/mpeg")
    script_text: Mapped[str] = mapped_column(Text, nullable=False, default="")
