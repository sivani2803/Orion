"""Regression model training, comparison, and evaluation."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

from app.ml.model_evaluation import (
    build_regression_performance_chart,
    evaluate_regression,
    extract_feature_importance,
)
from app.ml.preprocessing import build_preprocessor
from app.utils.dataframe_utils import make_json_safe


def train_and_compare_regressors(
    X: pd.DataFrame,
    y: pd.Series,
    *,
    numeric_features: list[str],
    categorical_features: list[str],
    target_column: str,
    test_size: float = 0.2,
    preferred_algorithm: str = "auto",
) -> dict[str, Any]:
    """Train Linear Regression, Random Forest, and Gradient Boosting and select the best model."""
    X_train, X_test, y_train, y_test = train_test_split(
        X, y.to_numpy(dtype=float), test_size=test_size, random_state=42
    )

    candidates = {
        "linear_regression": ("Linear Regression", LinearRegression()),
        "random_forest_regressor": (
            "Random Forest Regressor",
            RandomForestRegressor(n_estimators=120, max_depth=12, random_state=42, n_jobs=1),
        ),
        "gradient_boosting_regressor": (
            "Gradient Boosting Regressor",
            GradientBoostingRegressor(n_estimators=120, learning_rate=0.08, max_depth=4, random_state=42),
        ),
    }

    if preferred_algorithm != "auto" and preferred_algorithm in candidates:
        candidates = {preferred_algorithm: candidates[preferred_algorithm]}

    comparison_results: list[dict[str, Any]] = []
    trained_pipelines: dict[str, Pipeline] = {}
    predictions_by_algo: dict[str, np.ndarray] = {}

    for algo_key, (display_name, estimator) in candidates.items():
        preprocessor = build_preprocessor(numeric_features, categorical_features)
        pipe = Pipeline(steps=[("preprocessor", preprocessor), ("model", estimator)])
        pipe.fit(X_train, y_train)
        y_pred = pipe.predict(X_test)
        metrics = evaluate_regression(y_test, y_pred)
        trained_pipelines[algo_key] = pipe
        predictions_by_algo[algo_key] = y_pred
        comparison_results.append(
            {
                "algorithm": algo_key,
                "display_name": display_name,
                "metrics": metrics,
            }
        )

    # Select recommended model strictly by lowest holdout RMSE (tie-break: highest R2)
    comparison_results.sort(
        key=lambda item: (item["metrics"]["rmse"], -item["metrics"]["r2_score"])
    )
    best = comparison_results[0]
    best_key = best["algorithm"]
    best_pipe = trained_pipelines[best_key]
    best_preds = predictions_by_algo[best_key]
    feat_importance = extract_feature_importance(best_pipe, numeric_features, categorical_features)
    perf_chart = build_regression_performance_chart(
        y_test, best_preds, best["display_name"], target_column
    )

    return {
        "best_algorithm": best_key,
        "best_display_name": best["display_name"],
        "best_pipeline": best_pipe,
        "best_metrics": best["metrics"],
        "comparison_results": make_json_safe(comparison_results),
        "feature_importance": make_json_safe(feat_importance),
        "performance_chart": perf_chart,
        "train_rows": int(len(X_train)),
        "test_rows": int(len(X_test)),
    }
