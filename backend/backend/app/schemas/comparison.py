"""Schemas for comparative analytics across datasets, periods, categories, regions, and variables."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


ComparisonMode = Literal[
    "datasets",
    "time_periods",
    "categories",
    "regions",
    "variables",
]


class ComparisonRequest(BaseModel):
    primary_dataset_id: int
    primary_version_id: int | None = None
    secondary_dataset_id: int | None = None
    secondary_version_id: int | None = None
    comparison_mode: ComparisonMode
    metric_column: str | None = None
    secondary_metric_column: str | None = None
    dimension_column: str | None = None
    date_column: str | None = None
    period_granularity: Literal["year", "month"] = "year"
    period_a: str | None = None
    period_b: str | None = None
    group_a: str | None = None
    group_b: str | None = None
    variables: list[str] = Field(default_factory=list)

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "primary_dataset_id": 1,
                "comparison_mode": "categories",
                "dimension_column": "region",
                "metric_column": "revenue",
                "group_a": "North",
                "group_b": "South",
            }
        }
    )


class ComparisonResponse(BaseModel):
    id: int
    comparison_mode: str
    primary_dataset_id: int
    secondary_dataset_id: int | None = None
    compatibility_checks: dict[str, Any]
    metrics_comparison: dict[str, Any]
    distribution_comparison: dict[str, Any]
    rankings: list[dict[str, Any]]
    charts: list[dict[str, Any]]
    narrative: str
    used_ai: bool
    limitations: list[str]
    created_at: datetime
