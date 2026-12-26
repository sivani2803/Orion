"""Schemas for persistent user workspace and analytical history."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class HistoryTimelineItem(BaseModel):
    item_type: str
    item_id: int
    dataset_id: int | None = None
    version_id: int | None = None
    title: str
    details: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime


class WorkspaceHistoryResponse(BaseModel):
    user_id: int
    counts: dict[str, int]
    timeline: list[HistoryTimelineItem] = Field(default_factory=list)
    datasets: list[dict[str, Any]] = Field(default_factory=list)
    cleaning_operations: list[dict[str, Any]] = Field(default_factory=list)
    analyses: list[dict[str, Any]] = Field(default_factory=list)
    insights: list[dict[str, Any]] = Field(default_factory=list)
    visualizations: list[dict[str, Any]] = Field(default_factory=list)
    conversations: list[dict[str, Any]] = Field(default_factory=list)
    prediction_models: list[dict[str, Any]] = Field(default_factory=list)
    predictions: list[dict[str, Any]] = Field(default_factory=list)
    comparisons: list[dict[str, Any]] = Field(default_factory=list)
    reports: list[dict[str, Any]] = Field(default_factory=list)
