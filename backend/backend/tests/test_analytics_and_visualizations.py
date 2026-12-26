"""Tests for statistical analysis, correlations, anomalies, trends, insights, and Plotly charts."""

from __future__ import annotations

import pandas as pd
from fastapi.testclient import TestClient


def test_statistical_correlation_anomaly_trend_and_insights(
    client: TestClient, auth_headers: dict[str, str], uploaded_retail_dataset: dict
) -> None:
    ds_id = uploaded_retail_dataset["id"]

    # Statistics
    stats_resp = client.get(f"/api/v1/analytics/{ds_id}/statistics", headers=auth_headers)
    assert stats_resp.status_code == 200, stats_resp.text
    s_data = stats_resp.json()
    assert "revenue" in s_data["numerical_statistics"]
    assert "iqr" in s_data["numerical_statistics"]["revenue"]
    assert "skewness" in s_data["numerical_statistics"]["revenue"]
    assert len(s_data["grouped_aggregations"]) >= 1
    assert len(s_data["cross_tabulations"]) >= 1
    assert len(s_data["statistical_tests"]) >= 1

    # Correlations
    corr_resp = client.get(f"/api/v1/analytics/{ds_id}/correlations", headers=auth_headers)
    assert corr_resp.status_code == 200, corr_resp.text
    c_data = corr_resp.json()
    assert "revenue" in c_data["pearson_matrix"]
    assert "revenue" in c_data["spearman_matrix"]
    assert len(c_data["top_relationships"]) >= 1
    assert "causation" in c_data["causation_disclaimer"].lower()

    # Anomalies (IQR, Z-score, Isolation Forest)
    anom_resp = client.get(f"/api/v1/analytics/{ds_id}/anomalies", headers=auth_headers)
    assert anom_resp.status_code == 200, anom_resp.text
    a_data = anom_resp.json()
    assert "iqr" in a_data["methods_applied"]
    assert "isolation_forest" in a_data["methods_applied"]
    assert "revenue" in a_data["univariate_anomalies"]
    assert a_data["multivariate_anomalies"]["applied"] is True

    # Trends
    trend_resp = client.get(f"/api/v1/analytics/{ds_id}/trends", headers=auth_headers)
    assert trend_resp.status_code == 200, trend_resp.text
    t_data = trend_resp.json()
    assert "order_date" in t_data["date_columns_detected"]
    assert len(t_data["trends"]) >= 1

    # Insights (pattern discovery)
    ins_resp = client.get(f"/api/v1/analytics/{ds_id}/insights", headers=auth_headers)
    assert ins_resp.status_code == 200, ins_resp.text
    i_data = ins_resp.json()
    assert i_data["total_insights"] >= 3
    first_ins = i_data["insights"][0]
    assert first_ins["title"]
    assert first_ins["methodology"]
    assert first_ins["evidence"]
    assert first_ins["recommended_visualization"]

    # Executive Summary
    sum_resp = client.get(f"/api/v1/analytics/{ds_id}/summary", headers=auth_headers)
    assert sum_resp.status_code == 200, sum_resp.text
    sum_data = sum_resp.json()
    assert len(sum_data["most_meaningful_discoveries"]) >= 1
    assert len(sum_data["practical_recommendations"]) >= 1


def test_constant_column_handled_safely(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    df = pd.DataFrame(
        {
            "group": ["A", "A", "B", "B", "A", "B", "A", "B", "A", "B"],
            "constant_val": [5.0] * 10,
            "metric": [10, 12, 20, 22, 11, 21, 13, 25, 14, 24],
        }
    )
    up = client.post(
        "/api/v1/datasets/upload",
        headers=auth_headers,
        files={"file": ("constant_test.csv", df.to_csv(index=False).encode(), "text/csv")},
    )
    assert up.status_code == 201
    ds_id = up.json()["id"]

    stats_r = client.get(f"/api/v1/analytics/{ds_id}/statistics", headers=auth_headers)
    assert stats_r.status_code == 200
    assert stats_r.json()["numerical_statistics"]["constant_val"]["is_constant"] is True

    corr_r = client.get(f"/api/v1/analytics/{ds_id}/correlations", headers=auth_headers)
    assert corr_r.status_code == 200
    assert "constant_val" in corr_r.json()["excluded_constant_columns"]


def test_visualizations_and_negative_pie_guard(
    client: TestClient, auth_headers: dict[str, str], uploaded_retail_dataset: dict
) -> None:
    ds_id = uploaded_retail_dataset["id"]

    recs = client.get(f"/api/v1/visualizations/{ds_id}/recommendations", headers=auth_headers)
    assert recs.status_code == 200
    assert len(recs.json()["recommendations"]) >= 3

    # Bar chart with filter
    bar = client.post(
        f"/api/v1/visualizations/{ds_id}/generate",
        headers=auth_headers,
        json={
            "chart_type": "bar",
            "x_axis": "product_category",
            "y_axis": "revenue",
            "aggregation": "sum",
            "sort_by": "y",
            "sort_order": "desc",
        },
    )
    assert bar.status_code == 200, bar.text
    assert "data" in bar.json()["plotly_figure"]
    assert len(bar.json()["key_observations"]) >= 1

    # Heatmap
    hm = client.post(
        f"/api/v1/visualizations/{ds_id}/generate",
        headers=auth_headers,
        json={"chart_type": "heatmap"},
    )
    assert hm.status_code == 200

    # Grouped bar & bubble
    gb = client.post(
        f"/api/v1/visualizations/{ds_id}/generate",
        headers=auth_headers,
        json={
            "chart_type": "grouped_bar",
            "x_axis": "product_category",
            "y_axis": "revenue",
            "color_by": "region",
            "aggregation": "mean",
        },
    )
    assert gb.status_code == 200

    # Pie chart with negative values MUST be rejected
    neg_df = pd.DataFrame({"cat": ["A", "B", "C"], "profit": [100.0, -45.0, 60.0]})
    up_neg = client.post(
        "/api/v1/datasets/upload",
        headers=auth_headers,
        files={"file": ("neg.csv", neg_df.to_csv(index=False).encode(), "text/csv")},
    )
    neg_id = up_neg.json()["id"]
    bad_pie = client.post(
        f"/api/v1/visualizations/{neg_id}/generate",
        headers=auth_headers,
        json={"chart_type": "pie", "x_axis": "cat", "y_axis": "profit", "aggregation": "sum"},
    )
    assert bad_pie.status_code == 400
