"""ORION Storytelling Engine endpoints (/api/v1/storytelling)."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.repositories.analysis_repository import AnalysisRepository
from app.schemas.storytelling import StorytellingRequest, StorytellingResponse
from app.services.dataset_service import DatasetService
from app.services.storytelling_service import StorytellingService

router = APIRouter(prefix="/storytelling", tags=["Storytelling Engine"])
_dataset_service = DatasetService()
_story_service = StorytellingService()
_analysis_repo = AnalysisRepository()


@router.post(
    "/{dataset_id}/generate",
    response_model=StorytellingResponse,
    summary="Transform verified dataset analytics into a structured narrative story",
)
def generate_story(
    dataset_id: int,
    payload: StorytellingRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> StorytellingResponse:
    dataset, version, df = _dataset_service.load_version_dataframe(
        db, current_user, dataset_id, version_id=payload.version_id
    )
    story = _story_service.generate_story(
        db,
        dataset=dataset,
        version=version,
        df=df,
        narrative_style=payload.narrative_style,
        detail_level=payload.detail_level,
        focus_topic=payload.focus_topic,
    )
    _analysis_repo.record_analysis(
        db,
        user_id=current_user.id,
        dataset_id=dataset.id,
        version_id=version.id,
        analysis_type="storytelling",
        title=story["title"],
        parameters_json={
            "narrative_style": payload.narrative_style,
            "detail_level": payload.detail_level,
            "focus_topic": payload.focus_topic,
        },
        result_json=story,
    )
    return StorytellingResponse(**story)
