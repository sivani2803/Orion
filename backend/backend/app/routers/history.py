"""Persistent workspace history endpoints (/api/v1/history)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.schemas.history import WorkspaceHistoryResponse
from app.services.history_service import HistoryService

router = APIRouter(prefix="/history", tags=["Workspace History"])
_history_service = HistoryService()


@router.get(
    "",
    response_model=WorkspaceHistoryResponse,
    summary="Retrieve user's persistent analytical workspace history",
)
def get_workspace_history(
    dataset_id: int | None = Query(default=None),
    limit: int = Query(default=30, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WorkspaceHistoryResponse:
    return _history_service.get_workspace_history(
        db, current_user, dataset_id=dataset_id, limit=limit
    )
