"""User profile and preferences management endpoints (/api/v1/users)."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.schemas.auth import (
    PasswordChangeRequest,
    UserPreferenceSchema,
    UserProfileUpdateRequest,
    UserResponse,
)
from app.schemas.common import MessageResponse
from app.services.auth_service import AuthService

router = APIRouter(prefix="/users", tags=["Users"])
_auth_service = AuthService()


@router.get("/me", response_model=UserResponse, summary="Get current user profile")
def read_profile(current_user: User = Depends(get_current_user)) -> UserResponse:
    return UserResponse.model_validate(current_user)


@router.patch("/me", response_model=UserResponse, summary="Update user profile")
def update_profile(
    payload: UserProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserResponse:
    return _auth_service.update_profile(db, current_user, payload)


@router.put("/me/password", response_model=MessageResponse, summary="Change user password")
def change_password(
    payload: PasswordChangeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    _auth_service.change_password(db, current_user, payload)
    return MessageResponse(message="Password updated successfully.")


@router.get(
    "/me/preferences",
    response_model=UserPreferenceSchema,
    summary="Get analytical and storytelling preferences",
)
def get_preferences(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserPreferenceSchema:
    prefs = _auth_service.get_preferences(db, current_user)
    return UserPreferenceSchema.model_validate(prefs)


@router.put(
    "/me/preferences",
    response_model=UserPreferenceSchema,
    summary="Update analytical and storytelling preferences",
)
def update_preferences(
    payload: UserPreferenceSchema,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserPreferenceSchema:
    prefs = _auth_service.update_preferences(db, current_user, payload)
    return UserPreferenceSchema.model_validate(prefs)
