"""Schemas for the ORION Storytelling Engine."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


NarrativeStyle = Literal[
    "business_executive",
    "academic_researcher",
    "student_friendly",
    "technical_analyst",
    "general_audience",
]

DetailLevel = Literal["brief", "standard", "detailed"]


class StorytellingRequest(BaseModel):
    version_id: int | None = None
    narrative_style: NarrativeStyle = "business_executive"
    detail_level: DetailLevel = "standard"
    focus_topic: str | None = Field(default=None, max_length=300)

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "narrative_style": "business_executive",
                "detail_level": "standard",
                "focus_topic": "Revenue drivers and regional performance",
            }
        }
    )


class StorySection(BaseModel):
    heading: str
    epistemic_label: Literal["observation", "interpretation", "prediction", "recommendation", "limitation", "synthesis"]
    content: str
    supporting_metrics: dict[str, Any] = Field(default_factory=dict)


class StorytellingResponse(BaseModel):
    dataset_id: int
    dataset_name: str
    version_id: int
    version_number: int
    narrative_style: NarrativeStyle
    detail_level: DetailLevel
    used_ai_enhancement: bool
    model_name: str
    title: str
    executive_summary: str
    dataset_overview: str
    important_discoveries: list[str]
    supporting_evidence: list[dict[str, Any]]
    key_patterns: str
    trends: str
    variable_relationships: str
    anomalies: str
    predictive_insights: str
    practical_recommendations: list[str]
    analytical_limitations: list[str]
    final_conclusion: str
    sections: list[StorySection]
    full_narrative: str
