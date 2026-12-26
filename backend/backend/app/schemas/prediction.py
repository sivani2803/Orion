"""Schemas for predictive intelligence, model training, inference, and forecasting."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class TrainModelRequest(BaseModel):
    dataset_id: int
    version_id: int | None = None
    target_column: str
    task_type: Literal["auto", "regression", "classification"] = "auto"
    algorithm: str = Field(
        default="auto",
        description="auto | linear_regression | random_forest_regressor | gradient_boosting_regressor | logistic_regression | decision_tree_classifier | random_forest_classifier",
    )
    feature_columns: list[str] | None = None
    test_size: float = Field(default=0.2, ge=0.1, le=0.4)
    model_name: str | None = Field(default=None, max_length=200)

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "dataset_id": 1,
                "target_column": "total_sales",
                "task_type": "auto",
                "algorithm": "auto",
                "test_size": 0.2,
            }
        }
    )


class PredictRequest(BaseModel):
    model_id: int
    records: list[dict[str, Any]] = Field(min_length=1, max_length=500)

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "model_id": 1,
                "records": [{"quantity": 5, "unit_price": 49.99, "region": "North"}],
            }
        }
    )


class ForecastRequest(BaseModel):
    dataset_id: int
    version_id: int | None = None
    date_column: str
    target_column: str
    horizon: int = Field(default=6, ge=1, le=36)
    aggregation: Literal["sum", "mean", "median"] = "sum"
    algorithm: Literal["auto", "linear_trend", "exponential_smoothing", "arima"] = "auto"
    save_model: bool = True

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "dataset_id": 1,
                "date_column": "order_date",
                "target_column": "revenue",
                "horizon": 6,
                "aggregation": "sum",
            }
        }
    )


class PredictionModelResponse(BaseModel):
    id: int
    dataset_id: int
    version_id: int | None
    task_type: str
    algorithm: str
    model_name: str
    target_column: str
    feature_columns_json: list[str]
    date_column: str | None = None
    metrics_json: dict[str, Any]
    comparison_results_json: list[dict[str, Any]]
    feature_importance_json: list[dict[str, Any]]
    performance_chart_json: dict[str, Any]
    limitations: str
    is_recommended: bool
    status: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PredictResponse(BaseModel):
    prediction_result_id: int
    model_id: int
    task_type: str
    algorithm: str
    target_column: str
    predictions: list[dict[str, Any]]
    limitations: str
    created_at: datetime


class ForecastResponse(BaseModel):
    model_id: int | None = None
    prediction_result_id: int
    dataset_id: int
    version_id: int
    date_column: str
    target_column: str
    best_algorithm: str
    best_display_name: str
    metrics: dict[str, Any]
    comparison_results: list[dict[str, Any]]
    granularity: str
    train_periods: int
    test_periods: int
    historical: list[dict[str, Any]]
    forecasts: list[dict[str, Any]]
    performance_chart: dict[str, Any]
    limitations: str
