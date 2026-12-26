"""Model evaluation metrics, feature importance extraction, and performance visualization."""

from __future__ import annotations

from typing import Any

import numpy as np
import plotly.graph_objects as go
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    mean_absolute_error,
    precision_score,
    r2_score,
    recall_score,
    root_mean_squared_error,
)
from sklearn.pipeline import Pipeline

from app.utils.dataframe_utils import make_json_safe


def evaluate_regression(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
    """Compute MAE, RMSE, R2 score, and residual standard error."""
    mae = float(mean_absolute_error(y_true, y_pred))
    rmse = float(root_mean_squared_error(y_true, y_pred))
    r2 = float(r2_score(y_true, y_pred))
    residuals = y_true - y_pred
    res_std = float(np.std(residuals, ddof=1)) if len(residuals) > 1 else rmse
    return {
        "mae": round(mae, 4),
        "rmse": round(rmse, 4),
        "r2_score": round(r2, 4),
        "residual_std": round(res_std, 4),
    }


def evaluate_classification(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    labels: list[str],
) -> dict[str, Any]:
    """Compute accuracy, precision, recall, F1-score, and confusion matrix."""
    acc = float(accuracy_score(y_true, y_pred))
    prec = float(precision_score(y_true, y_pred, average="weighted", zero_division=0))
    rec = float(recall_score(y_true, y_pred, average="weighted", zero_division=0))
    f1 = float(f1_score(y_true, y_pred, average="weighted", zero_division=0))
    cm = confusion_matrix(y_true, y_pred, labels=labels).tolist()
    return {
        "accuracy": round(acc, 4),
        "precision": round(prec, 4),
        "recall": round(rec, 4),
        "f1_score": round(f1, 4),
        "class_labels": labels,
        "confusion_matrix": cm,
    }


def extract_feature_importance(
    pipeline: Pipeline,
    numeric_features: list[str],
    categorical_features: list[str],
) -> list[dict[str, Any]]:
    """Extract normalized feature importances or absolute linear coefficients mapped back to raw features."""
    preprocessor = pipeline.named_steps["preprocessor"]
    estimator = pipeline.named_steps["model"]

    try:
        feature_names = list(preprocessor.get_feature_names_out())
    except Exception:
        feature_names = numeric_features + categorical_features

    raw_weights: np.ndarray | None = None
    if hasattr(estimator, "feature_importances_"):
        raw_weights = np.asarray(estimator.feature_importances_, dtype=float)
    elif hasattr(estimator, "coef_"):
        coef = np.asarray(estimator.coef_, dtype=float)
        if coef.ndim > 1:
            raw_weights = np.mean(np.abs(coef), axis=0)
        else:
            raw_weights = np.abs(coef)

    if raw_weights is None or len(raw_weights) != len(feature_names):
        return []

    # Aggregate one-hot encoded categorical sub-features back to their original column names
    aggregated: dict[str, float] = {}
    for transformed_name, weight in zip(feature_names, raw_weights):
        clean_name = transformed_name
        if clean_name.startswith("num__"):
            base_col = clean_name[len("num__"):]
        elif clean_name.startswith("cat__"):
            rest = clean_name[len("cat__"):]
            matched_cat = next((c for c in categorical_features if rest.startswith(f"{c}_")), rest)
            base_col = matched_cat
        else:
            base_col = clean_name
        aggregated[base_col] = aggregated.get(base_col, 0.0) + float(weight)

    total = sum(aggregated.values()) or 1.0
    items = [
        {
            "feature": feat,
            "importance": round(val / total, 4),
            "raw_weight": round(val, 4),
        }
        for feat, val in aggregated.items()
    ]
    items.sort(key=lambda d: d["importance"], reverse=True)
    return items[:25]


def build_regression_performance_chart(
    y_test: np.ndarray, y_pred: np.ndarray, model_name: str, target_col: str
) -> dict[str, Any]:
    fig = go.Figure()
    yt = [round(float(v), 4) for v in y_test[:300]]
    yp = [round(float(v), 4) for v in y_pred[:300]]
    min_v = min(yt + yp) if yt and yp else 0.0
    max_v = max(yt + yp) if yt and yp else 1.0

    fig.add_trace(
        go.Scatter(
            x=yt,
            y=yp,
            mode="markers",
            name="Test Samples",
            marker={"color": "#4F46E5", "size": 8, "opacity": 0.8},
        )
    )
    fig.add_trace(
        go.Scatter(
            x=[min_v, max_v],
            y=[min_v, max_v],
            mode="lines",
            name="Ideal Fit (y = x)",
            line={"color": "#10B981", "dash": "dash", "width": 2},
        )
    )
    fig.update_layout(
        title=f"Actual vs. Predicted {target_col} ({model_name})",
        xaxis_title=f"Actual {target_col}",
        yaxis_title=f"Predicted {target_col}",
        template="plotly_white",
    )
    return make_json_safe(fig.to_plotly_json())


def build_classification_performance_chart(
    cm: list[list[int]], labels: list[str], model_name: str, target_col: str
) -> dict[str, Any]:
    fig = go.Figure(
        data=go.Heatmap(
            z=cm,
            x=labels,
            y=labels,
            colorscale="Blues",
            text=cm,
            texttemplate="%{text}",
        )
    )
    fig.update_layout(
        title=f"Confusion Matrix for {target_col} ({model_name})",
        xaxis_title="Predicted Label",
        yaxis_title="Actual Label",
        template="plotly_white",
    )
    return make_json_safe(fig.to_plotly_json())
