"""Tests for multi-format dataset uploads, profiling, preview/filtering, and versioned cleaning."""

from __future__ import annotations

import io
import json

import pandas as pd
from fastapi.testclient import TestClient


def test_multiformat_uploads_and_validation(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    df = pd.DataFrame(
        {
            "item_id": ["A1", "A2", "A3", "A4"],
            "category": ["Hardware", "Software", "Hardware", "Services"],
            "amount": [100.0, 250.5, 175.0, 310.0],
            "event_date": ["2025-01-01", "2025-01-05", "2025-01-10", "2025-01-15"],
        }
    )

    # XLSX upload
    xlsx_buf = io.BytesIO()
    df.to_excel(xlsx_buf, index=False, engine="openpyxl")
    xlsx_buf.seek(0)
    r_xlsx = client.post(
        "/api/v1/datasets/upload",
        headers=auth_headers,
        files={
            "file": (
                "sales_book.xlsx",
                xlsx_buf.getvalue(),
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        },
    )
    assert r_xlsx.status_code == 201, r_xlsx.text
    assert r_xlsx.json()["file_format"] == "xlsx"
    assert r_xlsx.json()["row_count"] == 4

    # JSON upload
    json_bytes = json.dumps(df.to_dict(orient="records")).encode("utf-8")
    r_json = client.post(
        "/api/v1/datasets/upload",
        headers=auth_headers,
        files={"file": ("records.json", json_bytes, "application/json")},
    )
    assert r_json.status_code == 201, r_json.text
    assert r_json.json()["file_format"] == "json"

    # TSV upload
    tsv_bytes = df.to_csv(sep="\t", index=False).encode("utf-8")
    r_tsv = client.post(
        "/api/v1/datasets/upload",
        headers=auth_headers,
        files={"file": ("records.tsv", tsv_bytes, "text/tab-separated-values")},
    )
    assert r_tsv.status_code == 201, r_tsv.text
    assert r_tsv.json()["file_format"] == "tsv"

    # Unsupported extension rejected
    bad_ext = client.post(
        "/api/v1/datasets/upload",
        headers=auth_headers,
        files={"file": ("malware.exe", b"MZbinary", "application/octet-stream")},
    )
    assert bad_ext.status_code == 400

    # Empty file rejected
    empty = client.post(
        "/api/v1/datasets/upload",
        headers=auth_headers,
        files={"file": ("empty.csv", b"", "text/csv")},
    )
    assert empty.status_code == 400


def test_profiling_preview_filtering_and_download(
    client: TestClient, auth_headers: dict[str, str], uploaded_retail_dataset: dict
) -> None:
    ds_id = uploaded_retail_dataset["id"]

    # Profile verification
    prof = client.get(f"/api/v1/datasets/{ds_id}/profile", headers=auth_headers)
    assert prof.status_code == 200, prof.text
    p_data = prof.json()
    assert p_data["dimensions"]["rows"] == 183
    assert p_data["dimensions"]["columns"] == 9
    assert "order_id" in p_data["identifier_columns"]
    assert p_data["duplicate_records"]["duplicate_rows"] == 3
    assert p_data["missing_summary"]["total_missing_cells"] >= 6
    assert 0 <= p_data["quality_assessment"]["overall_score"] < 100
    assert len(p_data["cleaning_recommendations"]) >= 1

    # Preview with pagination, sorting, and filtering
    filters = json.dumps([{"column": "product_category", "operator": "eq", "value": "Electronics"}])
    prev = client.get(
        f"/api/v1/datasets/{ds_id}/preview",
        headers=auth_headers,
        params={"page": 1, "page_size": 10, "sort_by": "revenue", "sort_order": "desc", "filters": filters},
    )
    assert prev.status_code == 200, prev.text
    prev_data = prev.json()
    assert prev_data["filtered_rows"] > 0
    assert prev_data["filtered_rows"] < prev_data["total_rows"]
    assert all(row["product_category"] == "Electronics" for row in prev_data["rows"])

    # Rename dataset
    renamed = client.patch(
        f"/api/v1/datasets/{ds_id}",
        headers=auth_headers,
        json={"name": "Retail Sales Renamed"},
    )
    assert renamed.status_code == 200
    assert renamed.json()["name"] == "Retail Sales Renamed"

    # Download original version
    dl = client.get(f"/api/v1/datasets/{ds_id}/download", headers=auth_headers)
    assert dl.status_code == 200
    assert "order_id" in dl.text


def test_cleaning_preview_apply_and_version_preservation(
    client: TestClient, auth_headers: dict[str, str], uploaded_retail_dataset: dict
) -> None:
    ds_id = uploaded_retail_dataset["id"]
    v1_id = uploaded_retail_dataset["current_version_id"]

    pipeline_ops = [
        {"op": "remove_duplicates", "params": {"keep": "first"}},
        {"op": "trim_whitespace", "columns": ["region"], "params": {"replace_placeholders": True}},
        {"op": "normalize_categorical", "columns": ["region"], "params": {"case": "title"}},
        {"op": "impute_median", "columns": ["unit_price", "profit"]},
        {"op": "treat_outliers", "columns": ["revenue"], "params": {"method": "iqr", "action": "clip"}},
    ]

    # Preview cleaning without creating new version
    preview_resp = client.post(
        f"/api/v1/datasets/{ds_id}/clean/preview",
        headers=auth_headers,
        json={"operations": pipeline_ops},
    )
    assert preview_resp.status_code == 200, preview_resp.text
    prev = preview_resp.json()
    assert prev["rows_before"] == 183
    assert prev["rows_after"] == 180
    assert prev["quality_score_after"] > prev["quality_score_before"]

    # Confirm versions count is still 1
    vers_before = client.get(f"/api/v1/datasets/{ds_id}/versions", headers=auth_headers)
    assert len(vers_before.json()) == 1

    # Apply cleaning -> creates v2 while preserving v1 untouched
    apply_resp = client.post(
        f"/api/v1/datasets/{ds_id}/clean/apply",
        headers=auth_headers,
        json={"operations": pipeline_ops, "summary_note": "Standard retail cleanup"},
    )
    assert apply_resp.status_code == 200, apply_resp.text
    applied = apply_resp.json()
    assert applied["new_version_number"] == 2
    assert applied["rows_after"] == 180
    assert applied["quality_score_after"] > applied["quality_score_before"]

    # Verify both v1 and v2 exist and v1 still has 183 rows
    vers_after = client.get(f"/api/v1/datasets/{ds_id}/versions", headers=auth_headers).json()
    assert len(vers_after) == 2
    assert vers_after[0]["id"] == v1_id
    assert vers_after[0]["is_original"] is True
    assert vers_after[0]["row_count"] == 183
    assert vers_after[1]["is_original"] is False
    assert vers_after[1]["row_count"] == 180

    # Verify cleaning history recorded
    hist = client.get(f"/api/v1/datasets/{ds_id}/clean/history", headers=auth_headers)
    assert hist.status_code == 200
    assert len(hist.json()) == 1

    # Delete dataset cleans up
    del_resp = client.delete(f"/api/v1/datasets/{ds_id}", headers=auth_headers)
    assert del_resp.status_code == 200
    assert client.get(f"/api/v1/datasets/{ds_id}", headers=auth_headers).status_code == 404
