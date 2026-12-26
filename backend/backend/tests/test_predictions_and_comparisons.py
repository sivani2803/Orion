"""Tests for predictive ML models (regression, classification, forecasting) and comparisons."""

from __future__ import annotations

import pandas as pd
from fastapi.testclient import TestClient


def test_regression_training_and_inference_with_intervals(
    client: TestClient, auth_headers: dict[str, str], uploaded_retail_dataset: dict
) -> None:
    ds_id = uploaded_retail_dataset["id"]

    train_resp = client.post(
        "/api/v1/predictions/train",
        headers=auth_headers,
        json={"dataset_id": ds_id, "target_column": "revenue", "task_type": "regression"},
    )
    assert train_resp.status_code == 200, train_resp.text
    model = train_resp.json()
    assert model["task_type"] == "regression"
    assert len(model["comparison_results_json"]) == 3
    assert "rmse" in model["metrics_json"]
    assert "r2_score" in model["metrics_json"]
    assert len(model["feature_importance_json"]) >= 1
    assert "data" in model["performance_chart_json"]

    # Single & batch predictions
    pred_resp = client.post(
        "/api/v1/predictions/predict",
        headers=auth_headers,
        json={
            "model_id": model["id"],
            "records": [
                {
                    "order_date": "2026-06-01",
                    "region": "North",
                    "product_category": "Electronics",
                    "unit_price": 320.0,
                    "quantity": 6,
                    "discount_pct": 0.05,
                    "profit": 450.0,
                }
            ],
        },
    )
    assert pred_resp.status_code == 200, pred_resp.text
    pred_item = pred_resp.json()["predictions"][0]
    assert isinstance(pred_item["predicted_value"], float)
    assert pred_item["prediction_interval_95"]["lower"] <= pred_item["predicted_value"]
    assert pred_item["prediction_interval_95"]["upper"] >= pred_item["predicted_value"]


def test_classification_training_and_inference(
    client: TestClient, auth_headers: dict[str, str], student_sample_bytes: bytes
) -> None:
    up = client.post(
        "/api/v1/datasets/upload",
        headers=auth_headers,
        files={"file": ("students.csv", student_sample_bytes, "text/csv")},
    )
    assert up.status_code == 201
    ds_id = up.json()["id"]

    train_resp = client.post(
        "/api/v1/predictions/train",
        headers=auth_headers,
        json={"dataset_id": ds_id, "target_column": "pass_status", "task_type": "auto"},
    )
    assert train_resp.status_code == 200, train_resp.text
    model = train_resp.json()
    assert model["task_type"] == "classification"
    assert len(model["comparison_results_json"]) == 3
    assert "accuracy" in model["metrics_json"]
    assert "f1_score" in model["metrics_json"]
    assert "confusion_matrix" in model["metrics_json"]

    pred_resp = client.post(
        "/api/v1/predictions/predict",
        headers=auth_headers,
        json={
            "model_id": model["id"],
            "records": [
                {
                    "assessment_date": "2025-05-01",
                    "department": "Computer Science",
                    "study_mode": "Full-Time",
                    "study_hours_weekly": 22.0,
                    "attendance_pct": 94.0,
                    "midterm_score": 88.0,
                    "final_score": 91.0,
                }
            ],
        },
    )
    assert pred_resp.status_code == 200, pred_resp.text
    p0 = pred_resp.json()["predictions"][0]
    assert p0["predicted_class"] in ("Pass", "Fail")
    assert "class_probabilities" in p0

    # List & get model
    list_r = client.get("/api/v1/predictions/models", headers=auth_headers)
    assert list_r.status_code == 200
    assert any(m["id"] == model["id"] for m in list_r.json())

    get_r = client.get(f"/api/v1/predictions/models/{model['id']}", headers=auth_headers)
    assert get_r.status_code == 200


def test_time_series_forecasting_and_insufficient_data_guard(
    client: TestClient, auth_headers: dict[str, str], uploaded_retail_dataset: dict
) -> None:
    ds_id = uploaded_retail_dataset["id"]

    fc = client.post(
        "/api/v1/predictions/forecast",
        headers=auth_headers,
        json={
            "dataset_id": ds_id,
            "date_column": "order_date",
            "target_column": "revenue",
            "horizon": 4,
            "aggregation": "sum",
        },
    )
    assert fc.status_code == 200, fc.text
    fc_data = fc.json()
    assert len(fc_data["forecasts"]) == 4
    assert len(fc_data["comparison_results"]) >= 2
    assert "rmse" in fc_data["metrics"]
    assert fc_data["forecasts"][0]["lower_95"] <= fc_data["forecasts"][0]["predicted_value"]

    # Reject too-small dataset for supervised training (< 20 rows)
    tiny_df = pd.DataFrame({"x": [1, 2, 3, 4, 5], "y": [2, 4, 6, 8, 10]})
    tiny_up = client.post(
        "/api/v1/datasets/upload",
        headers=auth_headers,
        files={"file": ("tiny.csv", tiny_df.to_csv(index=False).encode(), "text/csv")},
    )
    tiny_id = tiny_up.json()["id"]
    bad_train = client.post(
        "/api/v1/predictions/train",
        headers=auth_headers,
        json={"dataset_id": tiny_id, "target_column": "y"},
    )
    assert bad_train.status_code == 400


def test_comparative_analytics_modes(
    client: TestClient, auth_headers: dict[str, str], uploaded_retail_dataset: dict, retail_sample_bytes: bytes
) -> None:
    ds1_id = uploaded_retail_dataset["id"]

    # Upload second dataset for cross-dataset comparison
    up2 = client.post(
        "/api/v1/datasets/upload",
        headers=auth_headers,
        files={"file": ("retail_copy.csv", retail_sample_bytes, "text/csv")},
        data={"name": "Retail Benchmark"},
    )
    ds2_id = up2.json()["id"]

    # 1. Datasets comparison
    cmp_ds = client.post(
        "/api/v1/comparisons/generate",
        headers=auth_headers,
        json={
            "primary_dataset_id": ds1_id,
            "secondary_dataset_id": ds2_id,
            "comparison_mode": "datasets",
        },
    )
    assert cmp_ds.status_code == 200, cmp_ds.text
    assert cmp_ds.json()["compatibility_checks"]["compatible"] is True

    # 2. Time periods comparison (2024 vs 2025)
    cmp_tp = client.post(
        "/api/v1/comparisons/generate",
        headers=auth_headers,
        json={
            "primary_dataset_id": ds1_id,
            "comparison_mode": "time_periods",
            "date_column": "order_date",
            "metric_column": "revenue",
            "period_granularity": "year",
            "period_a": "2024",
            "period_b": "2025",
        },
    )
    assert cmp_tp.status_code == 200, cmp_tp.text
    assert "2024" in cmp_tp.json()["metrics_comparison"]

    # 3. Categories / Regions comparison
    cmp_cat = client.post(
        "/api/v1/comparisons/generate",
        headers=auth_headers,
        json={
            "primary_dataset_id": ds1_id,
            "comparison_mode": "categories",
            "dimension_column": "product_category",
            "metric_column": "revenue",
        },
    )
    assert cmp_cat.status_code == 200, cmp_cat.text
    assert len(cmp_cat.json()["rankings"]) >= 2

    # 4. Variables comparison
    cmp_var = client.post(
        "/api/v1/comparisons/generate",
        headers=auth_headers,
        json={
            "primary_dataset_id": ds1_id,
            "comparison_mode": "variables",
            "variables": ["revenue", "profit"],
        },
    )
    assert cmp_var.status_code == 200, cmp_var.text
    assert "primary_pair_difference" in cmp_var.json()["metrics_comparison"]
