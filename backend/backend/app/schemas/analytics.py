"""Schemas for automated statistics, correlations, anomalies, trends, insights, and summaries."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class StatisticsResponse(BaseModel):
    dataset_id: int
    version_id: int
    version_number: int
    numerical_statistics: dict[str, Any]
    categorical_frequencies: dict[str, Any]
    grouped_aggregations: list[dict[str, Any]]
    cross_tabulations: list[dict[str, Any]]
    statistical_tests: list[dict[str, Any]]
    interpretations: list[str]
    limitations: list[str]


class CorrelationPair(BaseModel):
    column_a: str
    column_b: str
    pearson_r: float | None
    pearson_p_value: float | None
    spearman_rho: float | None
    spearman_p_value: float | None
    strength: str
    direction: str
    interpretation: str


class CorrelationResponse(BaseModel):
    dataset_id: int
    version_id: int
    version_number: int
    columns: list[str]
    excluded_constant_columns: list[str] = Field(default_factory=list)
    pearson_matrix: dict[str, dict[str, float | None]]
    spearman_matrix: dict[str, dict[str, float | None]]
    top_relationships: list[CorrelationPair]
    causation_disclaimer: str


class AnomalyResponse(BaseModel):
    dataset_id: int
    version_id: int
    version_number: int
    total_rows_analyzed: int
    methods_applied: list[str]
    univariate_anomalies: dict[str, Any]
    multivariate_anomalies: dict[str, Any]
    consensus_anomaly_rows: list[dict[str, Any]]
    summary: str
    limitations: list[str]


class TrendSeriesAnalysis(BaseModel):
    date_column: str
    metric_column: str
    granularity: str
    periods_count: int
    direction: str
    slope: float
    p_value: float | None
    r_squared: float
    overall_change_pct: float | None
    average_period_growth_pct: float | None
    highest_period: dict[str, Any] | None
    lowest_period: dict[str, Any] | None
    significant_period_changes: list[dict[str, Any]]
    seasonality: dict[str, Any]
    time_series: list[dict[str, Any]]
    interpretation: str


class TrendResponse(BaseModel):
    dataset_id: int
    version_id: int
    version_number: int
    date_columns_detected: list[str]
    trends: list[TrendSeriesAnalysis]
    summary: str
    limitations: list[str]


class InsightItem(BaseModel):
    id: int | None = None
    title: str
    insight_type: str
    description: str
    evidence: dict[str, Any]
    methodology: str
    relevant_columns: list[str]
    recommended_visualization: dict[str, Any]
    limitations: str
    significance_score: float


class InsightsResponse(BaseModel):
    dataset_id: int
    version_id: int
    version_number: int
    total_insights: int
    insights: list[InsightItem]


class ExecutiveSummaryResponse(BaseModel):
    dataset_id: int
    dataset_name: str
    version_id: int
    version_number: int
    dataset_condition: dict[str, Any]
    data_quality_findings: dict[str, Any]
    most_meaningful_discoveries: list[dict[str, Any]]
    important_statistical_observations: list[str]
    potential_risks: list[str]
    relevant_opportunities: list[str]
    practical_recommendations: list[str]
    limitations: list[str]
