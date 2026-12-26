"""Schemas for PDF report generation and listing."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.storytelling import NarrativeStyle
from app.schemas.visualization import VisualizationFilters


class ReportGenerateRequest(BaseModel):
    version_id: int | None = None
    title: str | None = Field(default=None, max_length=255)
    narrative_style: NarrativeStyle = "business_executive"
    filters: VisualizationFilters = Field(default_factory=VisualizationFilters)
    include_charts: bool = True

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "title": "ORION Analytical Intelligence Report",
                "narrative_style": "business_executive",
                "include_charts": True,
            }
        }
    )


class ReportResponse(BaseModel):
    id: int
    dataset_id: int
    version_id: int | None
    title: str
    narrative_style: str
    file_size_bytes: int
    filters_json: dict[str, Any]
    sections_included_json: list[str]
    download_url: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
