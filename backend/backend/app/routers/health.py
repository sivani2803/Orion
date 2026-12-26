"""System health and background job status endpoints."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.schemas.common import HealthResponse, JobStatusResponse
from app.utils.job_manager import job_manager

router = APIRouter(tags=["System"])


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Check ORION backend service health",
)
def health_check(db: Session = Depends(get_db)) -> HealthResponse:
    """Verify API availability, database connectivity, and AI model configuration."""
    settings = get_settings()
    db_status = "healthy"
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        db_status = "unhealthy"

    return HealthResponse(
        status="ok" if db_status == "healthy" else "degraded",
        app_name=settings.APP_NAME,
        version=settings.APP_VERSION,
        tagline=settings.APP_TAGLINE,
        environment=settings.APP_ENV,
        database_status=db_status,
        groq_configured=bool(settings.GROQ_API_KEY.strip()),
        groq_model=settings.GROQ_MODEL,
        groq_model_capabilities=settings.groq_model_capabilities,
        timestamp=datetime.now(timezone.utc).isoformat(),
    )


@router.get(
    "/jobs/{job_id}",
    response_model=JobStatusResponse,
    summary="Get background job status",
)
def get_job_status(
    job_id: str,
    current_user: User = Depends(get_current_user),
) -> JobStatusResponse:
    """Retrieve status and result of a user-owned asynchronous analytical or ML job."""
    record = job_manager.get(job_id, user_id=current_user.id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Background job not found.",
        )
    return JobStatusResponse(
        job_id=record.job_id,
        job_type=record.job_type,
        status=record.status,
        created_at=record.created_at,
        started_at=record.started_at,
        completed_at=record.completed_at,
        result=record.result,
        error=record.error,
    )
