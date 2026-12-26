"""Data cleaning pipeline request and response schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


CleaningOpType = Literal[
    "remove_duplicates",
    "impute_mean",
    "impute_median",
    "impute_mode",
    "fill_forward",
    "fill_backward",
    "drop_missing_rows",
    "correct_dtypes",
    "normalize_dates",
    "trim_whitespace",
    "normalize_categorical",
    "scale_numerical",
    "encode_categorical",
    "treat_outliers",
    "drop_columns",
    "rename_columns",
]


class CleaningOperation(BaseModel):
    op: CleaningOpType
    columns: list[str] | None = None
    params: dict[str, Any] = Field(default_factory=dict)

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "op": "impute_median",
                "columns": ["price", "quantity"],
                "params": {},
            }
        }
    )


class CleaningPipelineRequest(BaseModel):
    version_id: int | None = Field(
        default=None,
        description="Source version ID. Defaults to the dataset's current active version.",
    )
    operations: list[CleaningOperation] = Field(min_length=1, max_length=50)
    summary_note: str = Field(default="", max_length=500)


class CleaningPreviewResponse(BaseModel):
    dataset_id: int
    source_version_id: int
    source_version_number: int
    rows_before: int
    rows_after: int
    columns_before: int
    columns_after: int
    quality_score_before: float
    quality_score_after: float
    columns_list_after: list[str]
    operation_reports: list[dict[str, Any]]
    sample_rows_before: list[dict[str, Any]]
    sample_rows_after: list[dict[str, Any]]


class CleaningApplyResponse(BaseModel):
    dataset_id: int
    source_version_id: int
    new_version_id: int
    new_version_number: int
    rows_before: int
    rows_after: int
    columns_before: int
    columns_after: int
    quality_score_before: float
    quality_score_after: float
    operation_reports: list[dict[str, Any]]
    cleaning_history_id: int
    created_at: datetime


class CleaningHistoryItem(BaseModel):
    id: int
    dataset_id: int
    source_version_id: int | None
    target_version_id: int | None
    operations_json: list[dict[str, Any]]
    rows_before: int
    rows_after: int
    columns_before: int
    columns_after: int
    changes_summary_json: dict[str, Any]
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
