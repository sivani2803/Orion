"""Authentication and user profile schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class UserRegisterRequest(BaseModel):
    email: EmailStr
    username: str = Field(min_length=3, max_length=50, pattern=r"^[A-Za-z0-9_.-]+$")
    full_name: str = Field(default="", max_length=150)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, value: str) -> str:
        if not any(c.isalpha() for c in value) or not any(c.isdigit() for c in value):
            raise ValueError("Password must contain at least one letter and one digit.")
        return value

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "email": "analyst@orion.ai",
                "username": "orion_analyst",
                "full_name": "Ada Lovelace",
                "password": "OrionPassword123",
            }
        }
    )


class UserLoginRequest(BaseModel):
    identifier: str = Field(
        min_length=3,
        max_length=255,
        description="Registered email address or username.",
    )
    password: str = Field(min_length=1, max_length=128)

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "identifier": "analyst@orion.ai",
                "password": "OrionPassword123",
            }
        }
    )


class UserPreferenceSchema(BaseModel):
    default_narrative_style: str = "business_executive"
    default_detail_level: str = "standard"
    preferred_chart_theme: str = "orion_indigo"
    allow_ai_sample_rows: bool = False
    default_forecast_horizon: int = Field(default=6, ge=1, le=60)
    preferences_json: dict[str, Any] = Field(default_factory=dict)

    model_config = ConfigDict(from_attributes=True)


class UserResponse(BaseModel):
    id: int
    email: str
    username: str
    full_name: str
    role: str
    is_active: bool
    created_at: datetime
    updated_at: datetime
    preferences: UserPreferenceSchema | None = None

    model_config = ConfigDict(from_attributes=True)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserResponse


class UserProfileUpdateRequest(BaseModel):
    full_name: str | None = Field(default=None, max_length=150)
    username: str | None = Field(default=None, min_length=3, max_length=50, pattern=r"^[A-Za-z0-9_.-]+$")


class PasswordChangeRequest(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def validate_password_strength(cls, value: str) -> str:
        if not any(c.isalpha() for c in value) or not any(c.isdigit() for c in value):
            raise ValueError("Password must contain at least one letter and one digit.")
        return value
