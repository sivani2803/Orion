"""Pydantic schemas for ORION Voice (/api/v1/voice)."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

BriefingType = Literal[
    "quick_briefing",
    "executive_briefing",
    "complete_story",
    "student_friendly",
    "custom_text",
]


class LanguageOption(BaseModel):
    code: str
    label: str
    native_label: str


class VoiceOption(BaseModel):
    id: str
    name: str
    language: str
    language_label: str
    gender: str
    style: str
    provider: str


class VoiceCapabilitiesResponse(BaseModel):
    backend_tts_available: bool
    active_provider: str
    provider_display_name: str
    browser_fallback_supported: bool = True
    supports_download: bool
    max_text_length: int
    supported_languages: list[LanguageOption]
    privacy_notice: str


class VoiceGenerateRequest(BaseModel):
    dataset_id: int | None = None
    version_id: int | None = None
    briefing_type: BriefingType = "executive_briefing"
    title: str | None = Field(default=None, max_length=255)
    text: str | None = Field(default=None, max_length=8000)
    language: str = Field(default="en-US", max_length=32)
    voice_id: str | None = Field(default=None, max_length=120)
    speed: float = Field(default=1.0, ge=0.75, le=2.0)
    save_to_history: bool = False


class VoiceGenerateResponse(BaseModel):
    id: int | None = None
    title: str
    briefing_type: str
    language: str
    voice_id: str
    voice_name: str
    provider: str
    mode: Literal["backend_audio", "browser_fallback"]
    script_text: str
    duration_seconds: float | None = None
    audio_url: str | None = None
    download_url: str | None = None
    saved: bool = False
    notice: str | None = None
    created_at: str


class AudioBriefingItem(BaseModel):
    id: int
    dataset_id: int | None = None
    version_id: int | None = None
    title: str
    briefing_type: str
    narrative_style: str
    language: str
    voice_id: str
    voice_name: str
    provider: str
    speed: float
    duration_seconds: float
    file_size_bytes: int
    audio_url: str
    download_url: str
    created_at: str
