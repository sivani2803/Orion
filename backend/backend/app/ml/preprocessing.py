"""Leakage-free scikit-learn preprocessing pipelines and task inference."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from fastapi import HTTPException, status
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from app.utils.dataframe_utils import infer_column_semantic_type, is_identifier_candidate


def infer_ml_task(
    df: pd.DataFrame,
    target_column: str,
    requested_task: str = "auto",
) -> str:
    """Infer whether supervised task should be regression or classification."""
    if target_column not in df.columns:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Target column '{target_column}' does not exist in dataset.",
        )

    if requested_task in ("regression", "classification"):
        return requested_task

    series = df[target_column].dropna()
    if series.empty:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Target column '{target_column}' has no non-null values.",
        )

    sem = infer_column_semantic_type(series, target_column)
    if sem in ("categorical", "boolean"):
        return "classification"

    if sem == "numerical":
        unique_count = int(series.nunique())
        is_integer_like = pd.api.types.is_integer_dtype(series) or bool(
            np.all(np.mod(pd.to_numeric(series, errors="coerce").dropna(), 1) == 0)
        )
        if is_integer_like and 2 <= unique_count <= 10 and len(series) >= 30:
            # Small discrete integer code with many repeated observations may be classification;
            # otherwise default to regression unless explicitly requested.
            min_class_count = int(series.value_counts().min())
            if unique_count <= 5 and min_class_count >= 5:
                return "classification"
        return "regression"

    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail=f"Target column '{target_column}' has semantic type '{sem}', which is unsupported for regression/classification.",
    )


def select_features_and_validate(
    df: pd.DataFrame,
    *,
    target_column: str,
    task_type: str,
    feature_columns: list[str] | None = None,
) -> tuple[pd.DataFrame, pd.Series, list[str], list[str], list[str]]:
    """Prepare clean X, y matrices, preventing identifier leakage and validating sample sufficiency."""
    work = df.dropna(subset=[target_column]).copy()
    if len(work) < 20:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Insufficient valid rows ({len(work)}) for supervised training; at least 20 required.",
        )

    if feature_columns:
        missing = [c for c in feature_columns if c not in work.columns]
        if missing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Requested feature column(s) not found: {missing}.",
            )
        candidates = [c for c in feature_columns if c != target_column]
    else:
        candidates = [c for c in work.columns if c != target_column]

    numeric_features: list[str] = []
    categorical_features: list[str] = []
    excluded_features: list[str] = []

    for col in candidates:
        sem = infer_column_semantic_type(work[col], col)
        if not feature_columns and is_identifier_candidate(work[col], col, sem):
            excluded_features.append(col)
            continue
        if sem == "numerical":
            coerced = pd.to_numeric(work[col], errors="coerce")
            if coerced.notna().sum() >= max(5, int(len(work) * 0.3)):
                work[col] = coerced
                numeric_features.append(col)
            else:
                excluded_features.append(col)
        elif sem in ("categorical", "boolean"):
            n_uniq = int(work[col].nunique(dropna=True))
            if 1 <= n_uniq <= 50:
                work[col] = work[col].astype(object).where(work[col].notna(), np.nan)
                categorical_features.append(col)
            else:
                excluded_features.append(col)
        elif sem == "datetime":
            # Extract safe numerical calendar features when date column is included
            dt = pd.to_datetime(work[col], errors="coerce")
            if dt.notna().sum() >= max(5, int(len(work) * 0.5)):
                yr_col = f"{col}__year"
                mo_col = f"{col}__month"
                dow_col = f"{col}__dayofweek"
                work[yr_col] = dt.dt.year
                work[mo_col] = dt.dt.month
                work[dow_col] = dt.dt.dayofweek
                numeric_features.extend([yr_col, mo_col, dow_col])
            else:
                excluded_features.append(col)

    selected = numeric_features + categorical_features
    if not selected:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No usable numerical or categorical predictor features remain after filtering identifiers and high-cardinality text.",
        )

    y = work[target_column]
    if task_type == "regression":
        y = pd.to_numeric(y, errors="coerce")
        valid_mask = y.notna() & np.isfinite(y)
        work = work.loc[valid_mask]
        y = y.loc[valid_mask]
        if len(y) < 20 or float(y.std(ddof=1)) == 0.0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Regression target lacks sufficient non-constant numerical records (need >= 20 and non-zero variance).",
            )
    else:
        y = y.astype(str).str.strip()
        class_counts = y.value_counts()
        if len(class_counts) < 2:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Classification target must contain at least 2 distinct classes.",
            )
        if int(class_counts.min()) < 2:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Every class in classification target must have at least 2 observations for train/test splitting.",
            )

    X = work[selected]
    return X, y, numeric_features, categorical_features, excluded_features


def build_preprocessor(
    numeric_features: list[str],
    categorical_features: list[str],
) -> ColumnTransformer:
    """Create an unfitted ColumnTransformer to be fitted strictly on training folds."""
    transformers: list[tuple[str, Any, list[str]]] = []
    if numeric_features:
        num_pipe = Pipeline(
            steps=[
                ("imputer", SimpleImputer(strategy="median")),
                ("scaler", StandardScaler()),
            ]
        )
        transformers.append(("num", num_pipe, numeric_features))

    if categorical_features:
        cat_pipe = Pipeline(
            steps=[
                ("imputer", SimpleImputer(strategy="most_frequent")),
                (
                    "encoder",
                    OneHotEncoder(handle_unknown="ignore", sparse_output=False, max_categories=30),
                ),
            ]
        )
        transformers.append(("cat", cat_pipe, categorical_features))

    return ColumnTransformer(transformers=transformers, remainder="drop")
