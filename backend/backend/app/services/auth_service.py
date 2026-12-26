"""Authentication and user account management service."""

from __future__ import annotations

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.user import User, UserPreference
from app.repositories.user_repository import UserRepository
from app.schemas.auth import (
    PasswordChangeRequest,
    TokenResponse,
    UserLoginRequest,
    UserPreferenceSchema,
    UserProfileUpdateRequest,
    UserRegisterRequest,
    UserResponse,
)
from app.utils.security import (
    create_access_token,
    hash_password,
    password_needs_rehash,
    verify_password,
)

ALLOWED_NARRATIVE_STYLES = {
    "business_executive",
    "academic_researcher",
    "student_friendly",
    "technical_analyst",
    "general_audience",
}

ALLOWED_DETAIL_LEVELS = {"brief", "standard", "detailed"}


class AuthService:
    """Handles user registration, JWT login, profile updates, and preferences."""

    def __init__(self, user_repo: UserRepository | None = None) -> None:
        self.user_repo = user_repo or UserRepository()

    def register(self, db: Session, payload: UserRegisterRequest) -> TokenResponse:
        if self.user_repo.get_by_email(db, payload.email):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email address already exists.",
            )
        if self.user_repo.get_by_username(db, payload.username):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This username is already taken.",
            )

        pw_hash = hash_password(payload.password)
        user = self.user_repo.create_user(
            db,
            email=payload.email,
            username=payload.username,
            full_name=payload.full_name,
            password_hash=pw_hash,
        )
        token, expires_in = create_access_token(subject=user.id, email=user.email)
        return TokenResponse(
            access_token=token,
            expires_in=expires_in,
            user=UserResponse.model_validate(user),
        )

    def login(self, db: Session, payload: UserLoginRequest) -> TokenResponse:
        user = self.user_repo.get_by_identifier(db, payload.identifier)
        if user is None or not verify_password(payload.password, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid credentials.",
                headers={"WWW-Authenticate": "Bearer"},
            )
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This user account has been deactivated.",
            )

        if password_needs_rehash(user.password_hash):
            user.password_hash = hash_password(payload.password)
            self.user_repo.save(db, user)

        token, expires_in = create_access_token(subject=user.id, email=user.email)
        return TokenResponse(
            access_token=token,
            expires_in=expires_in,
            user=UserResponse.model_validate(user),
        )

    def update_profile(
        self, db: Session, user: User, payload: UserProfileUpdateRequest
    ) -> UserResponse:
        if payload.username is not None and payload.username.lower() != user.username.lower():
            existing = self.user_repo.get_by_username(db, payload.username)
            if existing and existing.id != user.id:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="This username is already taken.",
                )
            user.username = payload.username.strip()

        if payload.full_name is not None:
            user.full_name = payload.full_name.strip()

        updated = self.user_repo.save(db, user)
        return UserResponse.model_validate(self.user_repo.get_by_id(db, updated.id) or updated)

    def change_password(self, db: Session, user: User, payload: PasswordChangeRequest) -> None:
        if not verify_password(payload.current_password, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Current password is incorrect.",
            )
        user.password_hash = hash_password(payload.new_password)
        self.user_repo.save(db, user)

    def get_preferences(self, db: Session, user: User) -> UserPreference:
        return self.user_repo.get_or_create_preferences(db, user.id)

    def update_preferences(
        self, db: Session, user: User, payload: UserPreferenceSchema
    ) -> UserPreference:
        if payload.default_narrative_style not in ALLOWED_NARRATIVE_STYLES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid narrative style. Allowed: {sorted(ALLOWED_NARRATIVE_STYLES)}.",
            )
        if payload.default_detail_level not in ALLOWED_DETAIL_LEVELS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid detail level. Allowed: {sorted(ALLOWED_DETAIL_LEVELS)}.",
            )
        prefs = self.user_repo.get_or_create_preferences(db, user.id)
        prefs.default_narrative_style = payload.default_narrative_style
        prefs.default_detail_level = payload.default_detail_level
        prefs.preferred_chart_theme = payload.preferred_chart_theme
        prefs.allow_ai_sample_rows = payload.allow_ai_sample_rows
        prefs.default_forecast_horizon = payload.default_forecast_horizon
        prefs.preferences_json = payload.preferences_json
        db.add(prefs)
        db.commit()
        db.refresh(prefs)
        return prefs
