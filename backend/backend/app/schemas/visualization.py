"""Schemas for interactive Plotly visualizations and chart recommendations."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


SupportedChartType = Literal[
    "bar",
    "line",
    "pie",
    "donut",
    "histogram",
    "scatter",
    "box",
    "heatmap",
    "area",
    "grouped_bar",
    "stacked_bar",
    "bubble",
]

SupportedAggregation = Literal["sum", "mean", "median", "count", "min", "max", "none"]


class NumericRangeFilter(BaseModel):
    column: str
    min_value: float | None = None
    max_value: float | None = None


class CategoryFilter(BaseModel):
    column: str
    values: list[str]


class DateRangeFilter(BaseModel):
    column: str
    start_date: str | None = None
    end_date: str | None = None


class VisualizationFilters(BaseModel):
    categories: list[CategoryFilter] = Field(default_factory=list)
    numeric_ranges: list[NumericRangeFilter] = Field(default_factory=list)
    date_range: DateRangeFilter | None = None
    drill_down: dict[str, str] = Field(
        default_factory=dict,
        description="Optional exact column->value drill-down selections.",
    )


class VisualizationGenerateRequest(BaseModel):
    version_id: int | None = None
    chart_type: SupportedChartType
    title: str | None = Field(default=None, max_length=200)
    x_axis: str | None = None
    y_axis: str | None = None
    color_by: str | None = None
    size_by: str | None = None
    aggregation: SupportedAggregation = "sum"
    sort_by: Literal["x", "y", "none"] = "none"
    sort_order: Literal["asc", "desc"] = "desc"
    limit: int = Field(default=25, ge=1, le=200)
    filters: VisualizationFilters = Field(default_factory=VisualizationFilters)
    save_to_history: bool = True

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "chart_type": "bar",
                "x_axis": "region",
                "y_axis": "revenue",
                "aggregation": "sum",
                "sort_by": "y",
                "sort_order": "desc",
                "limit": 15,
            }
        }
    )


class VisualizationResponse(BaseModel):
    id: int | None = None
    dataset_id: int
    version_id: int
    chart_title: str
    chart_type: str
    axis_labels: dict[str, str]
    data_series: list[dict[str, Any]]
    plotly_figure: dict[str, Any]
    chart_explanation: str
    key_observations: list[str]
    applied_filters: dict[str, Any]
    aggregation_method: str
    created_at: datetime | None = None


class ChartRecommendationItem(BaseModel):
    chart_type: SupportedChartType
    title: str
    x_axis: str | None = None
    y_axis: str | None = None
    color_by: str | None = None
    size_by: str | None = None
    aggregation: SupportedAggregation = "sum"
    rationale: str
    priority: int = 1


class VisualizationRecommendationsResponse(BaseModel):
    dataset_id: int
    version_id: int
    recommendations: list[ChartRecommendationItem]
