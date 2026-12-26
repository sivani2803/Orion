"""Shared Pydantic response schemas for ORION API."""

from __future__ import annotations

from typing import Any, Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class ErrorDetail(BaseModel):
    code: str
    message: str
    details: Any = None
    request_id: str | None = None


class ErrorResponse(BaseModel):
    success: bool = False
    error: ErrorDetail


class MessageResponse(BaseModel):
    success: bool = True
    message: str


class PaginatedResponse(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    page_size: int
    total_pages: int


class JobStatusResponse(BaseModel):
    job_id: str
    job_type: str
    status: str = Field(description="pending | running | completed | failed")
    created_at: str
    started_at: str | None = None
    completed_at: str | None = None
    result: Any = None
    error: str | None = None


class HealthResponse(BaseModel):
    status: str
    app_name: str
    version: str
    tagline: str
    environment: str
    database_status: str
    groq_configured: bool
    groq_model: str
    groq_model_capabilities: dict[str, Any]
    timestamp: str
