"""ORION Voice text-to-speech & audio briefing service."""

from __future__ import annotations

import logging
import re
import urllib.error
import urllib.request
import uuid
import xml.sax.saxutils as xml_utils
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.audio_briefing import AudioBriefing
from app.models.user import User
from app.schemas.voice import (
    AudioBriefingItem,
    LanguageOption,
    VoiceCapabilitiesResponse,
    VoiceGenerateRequest,
    VoiceGenerateResponse,
    VoiceOption,
)
from app.services.dataset_service import DatasetService
from app.services.storytelling_service import StorytellingService
from app.utils.security import safe_resolve_path

logger = logging.getLogger(__name__)

SUPPORTED_LANGUAGES: list[LanguageOption] = [
    LanguageOption(code="en-US", label="English (US)", native_label="English"),
    LanguageOption(code="en-IN", label="English (India)", native_label="English (IN)"),
    LanguageOption(code="te-IN", label="Telugu", native_label="తెలుగు"),
    LanguageOption(code="hi-IN", label="Hindi", native_label="हिन्दी"),
    LanguageOption(code="ta-IN", label="Tamil", native_label="தமிழ்"),
]

AZURE_VOICES: list[VoiceOption] = [
    VoiceOption(id="en-US-AvaNeural", name="Ava (Professional)", language="en-US", language_label="English (US)", gender="Female", style="Professional", provider="azure"),
    VoiceOption(id="en-US-AndrewNeural", name="Andrew (Conversational)", language="en-US", language_label="English (US)", gender="Male", style="Conversational", provider="azure"),
    VoiceOption(id="en-US-JennyNeural", name="Jenny (Calm)", language="en-US", language_label="English (US)", gender="Female", style="Calm", provider="azure"),
    VoiceOption(id="en-IN-NeerjaNeural", name="Neerja (Professional)", language="en-IN", language_label="English (India)", gender="Female", style="Professional", provider="azure"),
    VoiceOption(id="te-IN-ShrutiNeural", name="Shruti (Telugu)", language="te-IN", language_label="Telugu", gender="Female", style="Professional", provider="azure"),
    VoiceOption(id="te-IN-MohanNeural", name="Mohan (Telugu)", language="te-IN", language_label="Telugu", gender="Male", style="Calm", provider="azure"),
    VoiceOption(id="hi-IN-SwaraNeural", name="Swara (Hindi)", language="hi-IN", language_label="Hindi", gender="Female", style="Professional", provider="azure"),
    VoiceOption(id="hi-IN-MadhurNeural", name="Madhur (Hindi)", language="hi-IN", language_label="Hindi", gender="Male", style="Conversational", provider="azure"),
    VoiceOption(id="ta-IN-PallaviNeural", name="Pallavi (Tamil)", language="ta-IN", language_label="Tamil", gender="Female", style="Professional", provider="azure"),
    VoiceOption(id="ta-IN-ValluvarNeural", name="Valluvar (Tamil)", language="ta-IN", language_label="Tamil", gender="Male", style="Calm", provider="azure"),
]

ELEVENLABS_VOICES: list[VoiceOption] = [
    VoiceOption(id="21m00Tcm4TlvDq8ikWAM", name="Rachel (Professional)", language="en-US", language_label="Multilingual", gender="Female", style="Professional", provider="elevenlabs"),
    VoiceOption(id="pNInz6obpgDQGcFmaJgB", name="Adam (Conversational)", language="en-US", language_label="Multilingual", gender="Male", style="Conversational", provider="elevenlabs"),
    VoiceOption(id="EXAVITQu4vr4xnSDxMaL", name="Bella (Calm)", language="en-US", language_label="Multilingual", gender="Female", style="Calm", provider="elevenlabs"),
]


def _clean_text_for_speech(raw: str) -> str:
    """Strip markdown syntax into clean prose while preserving all numbers and punctuation."""
    text = re.sub(r"```[\s\S]*?```", " ", raw)
    text = re.sub(r"`([^`]+)`", r"\1", text)
    text = re.sub(r"!\[[^\]]*\]\([^)]+\)", " ", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"^#{1,6}\s*", "", text, flags=re.MULTILINE)
    text = re.sub(r"[*_~]+", "", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r"[ \t]{2,}", " ", text)
    return text.strip()


class VoiceService:
    """Manages hybrid TTS narration, grounded briefing scripts, and audio library persistence."""

    def __init__(
        self,
        dataset_service: DatasetService | None = None,
        storytelling_service: StorytellingService | None = None,
    ) -> None:
        self.dataset_service = dataset_service or DatasetService()
        self.storytelling_service = storytelling_service or StorytellingService()

    def _detect_provider(self) -> str:
        settings = get_settings()
        pref = settings.VOICE_PROVIDER.lower().strip()
        has_azure = bool(settings.AZURE_SPEECH_KEY.strip() and settings.AZURE_SPEECH_REGION.strip())
        has_eleven = bool(settings.ELEVENLABS_API_KEY.strip())

        if pref == "browser":
            return "browser"
        if pref == "azure" and has_azure:
            return "azure"
        if pref == "elevenlabs" and has_eleven:
            return "elevenlabs"
        if pref == "auto":
            if has_azure:
                return "azure"
            if has_eleven:
                return "elevenlabs"
        return "browser"

    def get_capabilities(self) -> VoiceCapabilitiesResponse:
        settings = get_settings()
        provider = self._detect_provider()
        backend_available = provider in {"azure", "elevenlabs"}
        display_names = {
            "azure": "Azure AI Speech (Neural)",
            "elevenlabs": "ElevenLabs Neural Voice",
            "browser": "Browser Web Speech API",
        }
        privacy_notice = (
            "Only the narration script text is sent to the configured external speech provider; datasets are never transmitted."
            if backend_available
            else "Narration runs locally in your browser using the Web Speech API. No text is sent to external TTS providers."
        )
        return VoiceCapabilitiesResponse(
            backend_tts_available=backend_available,
            active_provider=provider,
            provider_display_name=display_names[provider],
            browser_fallback_supported=True,
            supports_download=backend_available,
            max_text_length=settings.VOICE_MAX_TEXT_LENGTH,
            supported_languages=SUPPORTED_LANGUAGES,
            privacy_notice=privacy_notice,
        )

    def list_voices(self) -> list[VoiceOption]:
        provider = self._detect_provider()
        if provider == "azure":
            return AZURE_VOICES
        if provider == "elevenlabs":
            return ELEVENLABS_VOICES
        return []

    def _synthesize_azure(self, text: str, voice_id: str, language: str, speed: float) -> bytes:
        settings = get_settings()
        region = settings.AZURE_SPEECH_REGION.strip()
        key = settings.AZURE_SPEECH_KEY.strip()
        rate_pct = int(round((speed - 1.0) * 100))
        rate_str = f"{rate_pct:+d}%"
        escaped_text = xml_utils.escape(text)
        ssml = (
            f"<speak version='1.0' xml:lang='{xml_utils.escape(language)}'>"
            f"<voice xml:lang='{xml_utils.escape(language)}' name='{xml_utils.escape(voice_id)}'>"
            f"<prosody rate='{rate_str}'>{escaped_text}</prosody>"
            f"</voice></speak>"
        )
        url = f"https://{region}.tts.speech.microsoft.com/cognitiveservices/v1"
        req = urllib.request.Request(
            url,
            data=ssml.encode("utf-8"),
            headers={
                "Ocp-Apim-Subscription-Key": key,
                "Content-Type": "application/ssml+xml",
                "X-Microsoft-OutputFormat": "audio-24khz-48kbitrate-mono-mp3",
                "User-Agent": "ORION-Voice/1.0",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=25) as resp:
            return resp.read()

    def _synthesize_elevenlabs(self, text: str, voice_id: str) -> bytes:
        settings = get_settings()
        url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
        payload = json.dumps(
            {
                "text": text,
                "model_id": "eleven_multilingual_v2",
                "voice_settings": {"stability": 0.55, "similarity_boost": 0.75},
            }
        ).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=payload,
            headers={
                "xi-api-key": settings.ELEVENLABS_API_KEY.strip(),
                "Content-Type": "application/json",
                "Accept": "audio/mpeg",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=25) as resp:
            return resp.read()

    def _build_script_from_dataset(
        self,
        db: Session,
        current_user: User,
        payload: VoiceGenerateRequest,
    ) -> tuple[str, str, str, int | None]:
        assert payload.dataset_id is not None
        dataset, version, df = self.dataset_service.load_dataset_dataframe(
            db, current_user, payload.dataset_id, payload.version_id
        )

        style_map = {
            "quick_briefing": ("business_executive", "brief"),
            "executive_briefing": ("business_executive", "standard"),
            "complete_story": ("general_audience", "detailed"),
            "student_friendly": ("student_friendly", "standard"),
            "custom_text": ("business_executive", "standard"),
        }
        narrative_style, detail_level = style_map.get(
            payload.briefing_type, ("business_executive", "standard")
        )

        story = self.storytelling_service.generate_story(
            db,
            dataset=dataset,
            version=version,
            df=df,
            narrative_style=narrative_style,  # type: ignore[arg-type]
            detail_level=detail_level,  # type: ignore[arg-type]
        )

        if payload.briefing_type == "quick_briefing":
            discoveries = ". ".join(story.get("important_discoveries", [])[:3])
            raw_script = f"{story.get('title', dataset.name)}. {story.get('executive_summary', '')} Key findings: {discoveries}"
        elif payload.briefing_type == "complete_story":
            raw_script = story.get("full_narrative") or story.get("executive_summary", "")
        else:
            raw_script = (
                f"{story.get('title', dataset.name)}. "
                f"{story.get('executive_summary', '')} "
                f"{story.get('key_patterns', '')} "
                f"{story.get('final_conclusion', '')}"
            )

        title = payload.title or f"{dataset.name} — {payload.briefing_type.replace('_', ' ').title()}"
        return _clean_text_for_speech(raw_script), title, narrative_style, version.id

    def generate_briefing(
        self,
        db: Session,
        current_user: User,
        payload: VoiceGenerateRequest,
    ) -> VoiceGenerateResponse:
        settings = get_settings()
        if not payload.text and not payload.dataset_id:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Provide either narration text or a dataset_id.",
            )

        resolved_version_id = payload.version_id
        narrative_style = "business_executive"

        if payload.text and payload.text.strip():
            # Verify dataset ownership if dataset_id is also passed for metadata tagging
            if payload.dataset_id is not None:
                _, version, _ = self.dataset_service.load_dataset_dataframe(
                    db, current_user, payload.dataset_id, payload.version_id
                )
                resolved_version_id = version.id
            script_text = _clean_text_for_speech(payload.text)
            title = payload.title or "ORION Audio Briefing"
        else:
            script_text, title, narrative_style, resolved_version_id = self._build_script_from_dataset(
                db, current_user, payload
            )

        if not script_text:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Narration text is empty after formatting.",
            )

        if len(script_text) > settings.VOICE_MAX_TEXT_LENGTH:
            script_text = script_text[: settings.VOICE_MAX_TEXT_LENGTH].rsplit(" ", 1)[0] + "."

        provider = self._detect_provider()
        now_iso = datetime.now(timezone.utc).isoformat()
        estimated_seconds = round(max(2.0, (len(script_text.split()) / 150.0) * 60.0 / payload.speed), 1)

        if provider in {"azure", "elevenlabs"}:
            voice_list = AZURE_VOICES if provider == "azure" else ELEVENLABS_VOICES
            selected_voice = next(
                (v for v in voice_list if v.id == payload.voice_id),
                next((v for v in voice_list if v.language == payload.language), voice_list[0]),
            )
            try:
                audio_bytes = (
                    self._synthesize_azure(script_text, selected_voice.id, payload.language, payload.speed)
                    if provider == "azure"
                    else self._synthesize_elevenlabs(script_text, selected_voice.id)
                )
                max_bytes = settings.VOICE_MAX_FILE_SIZE_MB * 1024 * 1024
                if len(audio_bytes) > max_bytes:
                    raise ValueError("Generated audio exceeded configured file size limit.")

                if payload.save_to_history:
                    filename = f"orion_voice_{current_user.id}_{uuid.uuid4().hex[:12]}.mp3"
                    dest_path = safe_resolve_path(settings.audio_dir, filename)
                    dest_path.write_bytes(audio_bytes)

                    record = AudioBriefing(
                        user_id=current_user.id,
                        dataset_id=payload.dataset_id,
                        version_id=resolved_version_id,
                        title=title[:255],
                        briefing_type=payload.briefing_type,
                        narrative_style=narrative_style,
                        language=payload.language,
                        voice_id=selected_voice.id,
                        voice_name=selected_voice.name,
                        provider=provider,
                        speed=payload.speed,
                        duration_seconds=estimated_seconds,
                        file_path=filename,
                        file_size_bytes=len(audio_bytes),
                        mime_type="audio/mpeg",
                        script_text=script_text,
                    )
                    db.add(record)
                    db.commit()
                    db.refresh(record)

                    return VoiceGenerateResponse(
                        id=record.id,
                        title=record.title,
                        briefing_type=record.briefing_type,
                        language=record.language,
                        voice_id=record.voice_id,
                        voice_name=record.voice_name,
                        provider=provider,
                        mode="backend_audio",
                        script_text=script_text,
                        duration_seconds=estimated_seconds,
                        audio_url=f"/api/v1/voice/{record.id}/audio",
                        download_url=f"/api/v1/voice/{record.id}/audio?download=1",
                        saved=True,
                        notice=None,
                        created_at=record.created_at.isoformat(),
                    )
            except (urllib.error.URLError, TimeoutError, ValueError, OSError) as exc:
                logger.warning("External TTS provider '%s' failed; falling back to browser speech: %s", provider, exc)
                return VoiceGenerateResponse(
                    id=None,
                    title=title,
                    briefing_type=payload.briefing_type,
                    language=payload.language,
                    voice_id="browser-default",
                    voice_name="Browser Speech Synthesis",
                    provider="browser",
                    mode="browser_fallback",
                    script_text=script_text,
                    duration_seconds=estimated_seconds,
                    audio_url=None,
                    download_url=None,
                    saved=False,
                    notice=f"External TTS provider ({provider}) was unavailable; using browser narration instead.",
                    created_at=now_iso,
                )

        # Default lightweight browser narration mode
        return VoiceGenerateResponse(
            id=None,
            title=title,
            briefing_type=payload.briefing_type,
            language=payload.language,
            voice_id=payload.voice_id or "browser-default",
            voice_name="Browser Web Speech",
            provider="browser",
            mode="browser_fallback",
            script_text=script_text,
            duration_seconds=estimated_seconds,
            audio_url=None,
            download_url=None,
            saved=False,
            notice=None,
            created_at=now_iso,
        )

    def list_history(
        self,
        db: Session,
        current_user: User,
        dataset_id: int | None = None,
    ) -> list[AudioBriefingItem]:
        stmt = select(AudioBriefing).where(AudioBriefing.user_id == current_user.id)
        if dataset_id is not None:
            stmt = stmt.where(AudioBriefing.dataset_id == dataset_id)
        stmt = stmt.order_by(desc(AudioBriefing.created_at)).limit(50)
        rows = db.execute(stmt).scalars().all()
        return [
            AudioBriefingItem(
                id=r.id,
                dataset_id=r.dataset_id,
                version_id=r.version_id,
                title=r.title,
                briefing_type=r.briefing_type,
                narrative_style=r.narrative_style,
                language=r.language,
                voice_id=r.voice_id,
                voice_name=r.voice_name,
                provider=r.provider,
                speed=r.speed,
                duration_seconds=r.duration_seconds,
                file_size_bytes=r.file_size_bytes,
                audio_url=f"/api/v1/voice/{r.id}/audio",
                download_url=f"/api/v1/voice/{r.id}/audio?download=1",
                created_at=r.created_at.isoformat(),
            )
            for r in rows
        ]

    def resolve_audio_download(
        self,
        db: Session,
        current_user: User,
        briefing_id: int,
    ) -> tuple[Path, str]:
        settings = get_settings()
        record = db.execute(
            select(AudioBriefing).where(
                AudioBriefing.id == briefing_id,
                AudioBriefing.user_id == current_user.id,
            )
        ).scalar_one_or_none()
        if record is None or not record.file_path:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Audio briefing not found.",
            )
        resolved = safe_resolve_path(settings.audio_dir, record.file_path)
        if not resolved.exists() or not resolved.is_file():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Audio file is missing from storage.",
            )
        safe_name = re.sub(r"[^a-zA-Z0-9_-]+", "_", record.title).strip("_")[:60] or f"orion_voice_{record.id}"
        return resolved, f"{safe_name}.mp3"

    def delete_briefing(
        self,
        db: Session,
        current_user: User,
        briefing_id: int,
    ) -> None:
        settings = get_settings()
        record = db.execute(
            select(AudioBriefing).where(
                AudioBriefing.id == briefing_id,
                AudioBriefing.user_id == current_user.id,
            )
        ).scalar_one_or_none()
        if record is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Audio briefing not found.",
            )
        if record.file_path:
            try:
                resolved = safe_resolve_path(settings.audio_dir, record.file_path)
                if resolved.exists() and resolved.is_file():
                    resolved.unlink()
            except Exception as exc:
                logger.warning("Could not delete audio file %s: %s", record.file_path, exc)
        db.delete(record)
        db.commit()
