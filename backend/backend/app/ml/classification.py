"""Classification model training, comparison, and evaluation."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.tree import DecisionTreeClassifier

from app.ml.model_evaluation import (
    build_classification_performance_chart,
    evaluate_classification,
    extract_feature_importance,
)
from app.ml.preprocessing import build_preprocessor
from app.utils.dataframe_utils import make_json_safe


def train_and_compare_classifiers(
    X: pd.DataFrame,
    y: pd.Series,
    *,
    numeric_features: list[str],
    categorical_features: list[str],
    target_column: str,
    test_size: float = 0.2,
    preferred_algorithm: str = "auto",
) -> dict[str, Any]:
    """Train Logistic Regression, Decision Tree, and Random Forest classifiers and select best."""
    y_arr = y.to_numpy(dtype=str)
    class_counts = pd.Series(y_arr).value_counts()
    can_stratify = bool(int(class_counts.min()) >= 2 and int(len(y_arr) * test_size) >= len(class_counts))

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y_arr,
        test_size=test_size,
        random_state=42,
        stratify=y_arr if can_stratify else None,
    )

    labels = sorted(np.unique(y_arr).tolist())

    candidates = {
        "logistic_regression": (
            "Logistic Regression",
            LogisticRegression(max_iter=1000, random_state=42),
        ),
        "decision_tree_classifier": (
            "Decision Tree Classifier",
            DecisionTreeClassifier(max_depth=10, min_samples_leaf=2, random_state=42),
        ),
        "random_forest_classifier": (
            "Random Forest Classifier",
            RandomForestClassifier(n_estimators=120, max_depth=12, random_state=42, n_jobs=1),
        ),
    }

    if preferred_algorithm != "auto" and preferred_algorithm in candidates:
        candidates = {preferred_algorithm: candidates[preferred_algorithm]}

    comparison_results: list[dict[str, Any]] = []
    trained_pipelines: dict[str, Pipeline] = {}

    for algo_key, (display_name, estimator) in candidates.items():
        preprocessor = build_preprocessor(numeric_features, categorical_features)
        pipe = Pipeline(steps=[("preprocessor", preprocessor), ("model", estimator)])
        pipe.fit(X_train, y_train)
        y_pred = pipe.predict(X_test)
        metrics = evaluate_classification(y_test, y_pred, labels)
        trained_pipelines[algo_key] = pipe
        comparison_results.append(
            {
                "algorithm": algo_key,
                "display_name": display_name,
                "metrics": metrics,
            }
        )

    # Select recommended model by highest weighted F1-score, tie-breaking by accuracy
    comparison_results.sort(
        key=lambda item: (-item["metrics"]["f1_score"], -item["metrics"]["accuracy"])
    )
    best = comparison_results[0]
    best_key = best["algorithm"]
    best_pipe = trained_pipelines[best_key]
    feat_importance = extract_feature_importance(best_pipe, numeric_features, categorical_features)
    perf_chart = build_classification_performance_chart(
        best["metrics"]["confusion_matrix"],
        labels,
        best["display_name"],
        target_column,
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
        "class_labels": labels,
    }
