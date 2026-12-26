"""Strict Pydantic and schema validation for AI-generated analytical execution plans."""

from __future__ import annotations

from fastapi import HTTPException, status
import pandas as pd

from app.schemas.assistant import QueryPlan
from app.utils.dataframe_utils import infer_column_semantic_type, is_identifier_candidate


class QueryValidator:
    """Validates every column, filter, and operation in a QueryPlan against the dataset schema."""

    NUMERIC_REQUIRED_OPS = {"sum", "mean", "median", "min", "max", "rank", "forecast"}

    def validate(self, plan: QueryPlan, df: pd.DataFrame) -> QueryPlan:
        cols = set(df.columns)
        sem_types = {col: infer_column_semantic_type(df[col], col) for col in df.columns}
        num_cols = [
            c for c in df.columns
            if sem_types[c] == "numerical" and not is_identifier_candidate(df[c], c, sem_types[c])
        ]
        dt_cols = [c for c in df.columns if sem_types[c] == "datetime"]

        # Validate referenced columns exist in dataset
        for field_name, col_val in (
            ("target_column", plan.target_column),
            ("group_by", plan.group_by),
            ("date_column", plan.date_column),
            ("secondary_column", plan.secondary_column),
        ):
            if col_val is not None and col_val not in cols:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Execution plan referenced unknown {field_name} '{col_val}'.",
                )

        for flt in plan.filters:
            if flt.column not in cols:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Execution plan filter referenced unknown column '{flt.column}'.",
                )

        # Auto-heal safe missing target for numeric operations if LLM omitted it, otherwise fail cleanly
        if plan.operation in self.NUMERIC_REQUIRED_OPS:
            if plan.target_column is None:
                if num_cols:
                    plan.target_column = num_cols[0]
                else:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Operation '{plan.operation}' requires a numerical column, but none exist in this dataset.",
                    )
            elif sem_types[plan.target_column] != "numerical":
                # Try numeric check in case column contains numeric values
                coerced = pd.to_numeric(df[plan.target_column], errors="coerce")
                if coerced.notna().sum() == 0:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Column '{plan.target_column}' is non-numerical and cannot be used with '{plan.operation}'.",
                    )

        if plan.operation == "forecast" and plan.date_column is None:
            if dt_cols:
                plan.date_column = dt_cols[0]
            else:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Time-series forecasting requires a date/time column in the dataset.",
                )

        return plan
