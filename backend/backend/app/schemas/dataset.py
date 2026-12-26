"""Dataset upload, profiling, preview, and version schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class DatasetColumnSchema(BaseModel):
    id: int
    column_name: str
    position: int
    raw_dtype: str
    semantic_type: str
    unique_count: int
    missing_count: int
    missing_percentage: float
    is_identifier: bool
    invalid_count: int
    inconsistent_values_json: list[str] = Field(default_factory=list)
    stats_json: dict[str, Any] = Field(default_factory=dict)

    model_config = ConfigDict(from_attributes=True)


class DatasetVersionSchema(BaseModel):
    id: int
    dataset_id: int
    version_number: int
    file_format: str
    row_count: int
    column_count: int
    quality_score: float
    is_original: bool
    summary_note: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class DatasetResponse(BaseModel):
    id: int
    user_id: int
    name: str
    description: str
    original_filename: str
    file_format: str
    file_size_bytes: int
    current_version_id: int | None
    current_version_number: int
    row_count: int
    column_count: int
    quality_score: float
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class DatasetDetailResponse(DatasetResponse):
    versions: list[DatasetVersionSchema] = Field(default_factory=list)
    columns: list[DatasetColumnSchema] = Field(default_factory=list)


class DatasetUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)


class QualityScoreBreakdown(BaseModel):
    overall_score: float
    grade: str
    completeness_score: float
    uniqueness_score: float
    consistency_score: float
    validity_score: float
    explanation: str
    deductions: list[str] = Field(default_factory=list)


class DatasetProfileResponse(BaseModel):
    dataset_id: int
    dataset_name: str
    version_id: int
    version_number: int
    is_original: bool
    dimensions: dict[str, int]
    column_type_summary: dict[str, list[str]]
    duplicate_records: dict[str, Any]
    missing_summary: dict[str, Any]
    identifier_columns: list[str]
    quality_assessment: QualityScoreBreakdown
    columns: list[DatasetColumnSchema]
    descriptive_statistics: dict[str, Any]
    cleaning_recommendations: list[dict[str, Any]] = Field(default_factory=list)


class PreviewFilterCondition(BaseModel):
    column: str
    operator: str = Field(
        default="eq",
        description="eq | ne | gt | gte | lt | lte | contains | in | is_null | not_null",
    )
    value: Any = None


class DatasetPreviewResponse(BaseModel):
    dataset_id: int
    version_id: int
    version_number: int
    columns: list[str]
    rows: list[dict[str, Any]]
    total_rows: int
    filtered_rows: int
    page: int
    page_size: int
    total_pages: int
