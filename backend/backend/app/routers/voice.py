"""ORION Voice text-to-speech endpoints (/api/v1/voice)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.schemas.common import MessageResponse
from app.schemas.voice import (
    AudioBriefingItem,
    VoiceCapabilitiesResponse,
    VoiceGenerateRequest,
    VoiceGenerateResponse,
    VoiceOption,
)
from app.services.voice_service import VoiceService

router = APIRouter(prefix="/voice", tags=["ORION Voice"])
_voice_service = VoiceService()


@router.get(
    "/capabilities",
    response_model=VoiceCapabilitiesResponse,
    summary="Inspect available TTS providers, languages, and privacy notice",
)
def get_voice_capabilities(
    _current_user: User = Depends(get_current_user),
) -> VoiceCapabilitiesResponse:
    return _voice_service.get_capabilities()


@router.get(
    "/voices",
    response_model=list[VoiceOption],
    summary="List backend neural voices when an external TTS provider is configured",
)
def list_voices(
    _current_user: User = Depends(get_current_user),
) -> list[VoiceOption]:
    return _voice_service.list_voices()


@router.post(
    "/generate",
    response_model=VoiceGenerateResponse,
    summary="Generate grounded narration script and optional backend MP3 audio",
)
def generate_voice_briefing(
    payload: VoiceGenerateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> VoiceGenerateResponse:
    return _voice_service.generate_briefing(db, current_user, payload)


@router.get(
    "/history",
    response_model=list[AudioBriefingItem],
    summary="List saved audio briefings owned by the current user",
)
def list_voice_history(
    dataset_id: int | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[AudioBriefingItem]:
    return _voice_service.list_history(db, current_user, dataset_id=dataset_id)


@router.get(
    "/{briefing_id}/audio",
    summary="Stream or download a saved MP3 audio briefing",
)
def get_briefing_audio(
    briefing_id: int,
    download: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FileResponse:
    path, filename = _voice_service.resolve_audio_download(db, current_user, briefing_id)
    headers = (
        {"Content-Disposition": f'attachment; filename="{filename}"'}
        if download
        else {"Content-Disposition": f'inline; filename="{filename}"'}
    )
    return FileResponse(path=str(path), media_type="audio/mpeg", headers=headers)


@router.delete(
    "/{briefing_id}",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Delete a saved audio briefing",
)
def delete_briefing(
    briefing_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    _voice_service.delete_briefing(db, current_user, briefing_id)
    return MessageResponse(success=True, message="Audio briefing deleted.")
