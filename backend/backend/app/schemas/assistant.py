"""Pydantic schemas for ORION AI conversational assistant and structured query plans."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


AllowedIntent = Literal[
    "aggregation",
    "ranking",
    "filtering",
    "comparison",
    "correlation",
    "trend_analysis",
    "anomaly_detection",
    "prediction_forecast",
    "dataset_summary",
    "chart_explanation",
]

AllowedOperation = Literal[
    "sum",
    "mean",
    "median",
    "count",
    "min",
    "max",
    "rank",
    "compare",
    "correlation",
    "trend",
    "anomaly",
    "forecast",
    "summary",
    "filter",
]


class PlanFilter(BaseModel):
    column: str
    operator: Literal["eq", "ne", "gt", "gte", "lt", "lte", "contains", "in", "year_eq"] = "eq"
    value: Any


class QueryPlan(BaseModel):
    """Strictly validated execution plan produced by intent/query planner."""

    intent: AllowedIntent
    operation: AllowedOperation
    target_column: str | None = None
    group_by: str | None = None
    date_column: str | None = None
    secondary_column: str | None = None
    filters: list[PlanFilter] = Field(default_factory=list)
    compare_values: list[str] = Field(default_factory=list)
    sort_order: Literal["asc", "desc"] = "desc"
    limit: int = Field(default=10, ge=1, le=100)
    forecast_periods: int = Field(default=3, ge=1, le=24)
    recommended_chart_type: str | None = None
    reasoning: str = ""


class AssistantChatRequest(BaseModel):
    dataset_id: int
    version_id: int | None = None
    conversation_id: int | None = None
    question: str = Field(min_length=2, max_length=2000)
    allow_sample_rows: bool = Field(
        default=False,
        description="Explicit authorization to include anonymized sample row context with external LLM (disabled by default).",
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "dataset_id": 1,
                "question": "Which product category has the highest total sales?",
            }
        }
    )


class ConversationMessageSchema(BaseModel):
    id: int
    role: str
    content: str
    intent: str | None = None
    execution_plan_json: dict[str, Any] | None = None
    computed_result_json: dict[str, Any] | None = None
    visualization_json: dict[str, Any] | None = None
    used_fallback: bool = False
    model_name: str | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AssistantChatResponse(BaseModel):
    conversation_id: int
    dataset_id: int
    version_id: int
    message_id: int
    question: str
    intent: str
    execution_plan: dict[str, Any]
    computed_result: dict[str, Any]
    recommended_visualization: dict[str, Any] | None = None
    narrative: str
    used_fallback: bool
    model_name: str
    created_at: datetime


class ConversationSummaryResponse(BaseModel):
    id: int
    dataset_id: int | None
    version_id: int | None
    title: str
    created_at: datetime
    updated_at: datetime
    message_count: int = 0

    model_config = ConfigDict(from_attributes=True)


class ConversationDetailResponse(BaseModel):
    id: int
    dataset_id: int | None
    version_id: int | None
    title: str
    created_at: datetime
    updated_at: datetime
    messages: list[ConversationMessageSchema]
