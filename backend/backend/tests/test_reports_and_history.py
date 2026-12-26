"""Tests for PDF report generation, secure downloads, workspace history, health, and async jobs."""

from __future__ import annotations

import time

from fastapi.testclient import TestClient


def test_pdf_report_generation_download_and_isolation(
    client: TestClient,
    auth_headers: dict[str, str],
    second_user_headers: dict[str, str],
    uploaded_retail_dataset: dict,
) -> None:
    ds_id = uploaded_retail_dataset["id"]

    gen_resp = client.post(
        f"/api/v1/reports/{ds_id}/generate",
        headers=auth_headers,
        json={
            "title": "Retail Executive PDF Brief",
            "narrative_style": "business_executive",
            "include_charts": True,
        },
    )
    assert gen_resp.status_code == 201, gen_resp.text
    rep = gen_resp.json()
    assert rep["file_size_bytes"] > 2000
    assert "Executive Summary" in rep["sections_included_json"]

    # List reports
    list_resp = client.get("/api/v1/reports", headers=auth_headers)
    assert list_resp.status_code == 200
    assert len(list_resp.json()) == 1

    # Download PDF binary and check magic header
    dl_resp = client.get(f"/api/v1/reports/{rep['id']}/download", headers=auth_headers)
    assert dl_resp.status_code == 200
    assert dl_resp.headers["content-type"] == "application/pdf"
    assert dl_resp.content.startswith(b"%PDF-")

    # Cross-user download blocked
    other_dl = client.get(f"/api/v1/reports/{rep['id']}/download", headers=second_user_headers)
    assert other_dl.status_code == 403


def test_persistent_history_health_and_background_jobs(
    client: TestClient, auth_headers: dict[str, str], uploaded_retail_dataset: dict
) -> None:
    ds_id = uploaded_retail_dataset["id"]

    # Health check
    health = client.get("/api/v1/health")
    assert health.status_code == 200
    h_data = health.json()
    assert h_data["status"] == "ok"
    assert h_data["app_name"] == "ORION"
    assert h_data["database_status"] == "healthy"

    # Trigger analytics, chart, chat, and report to populate history
    client.get(f"/api/v1/analytics/{ds_id}/insights", headers=auth_headers)
    client.post(
        f"/api/v1/visualizations/{ds_id}/generate",
        headers=auth_headers,
        json={"chart_type": "bar", "x_axis": "region", "y_axis": "revenue", "aggregation": "sum"},
    )
    client.post(
        "/api/v1/assistant/chat",
        headers=auth_headers,
        json={"dataset_id": ds_id, "question": "What is the average revenue?"},
    )

    hist = client.get("/api/v1/history", headers=auth_headers)
    assert hist.status_code == 200, hist.text
    h = hist.json()
    assert h["counts"]["datasets"] == 1
    assert h["counts"]["insights"] >= 1
    assert h["counts"]["visualizations"] >= 1
    assert h["counts"]["conversations"] >= 1
    assert len(h["timeline"]) >= 3

    # Background job execution & polling
    job_resp = client.post(f"/api/v1/analytics/{ds_id}/jobs/insights", headers=auth_headers)
    assert job_resp.status_code == 200
    job_id = job_resp.json()["job_id"]

    status_data = None
    for _ in range(30):
        poll = client.get(f"/api/v1/jobs/{job_id}", headers=auth_headers)
        assert poll.status_code == 200
        status_data = poll.json()
        if status_data["status"] in ("completed", "failed"):
            break
        time.sleep(0.1)

    assert status_data is not None
    assert status_data["status"] == "completed"
    assert isinstance(status_data["result"], list)
