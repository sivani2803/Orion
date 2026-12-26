"""Tests for authentication, user profiles/preferences, and strict resource isolation."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_register_login_and_profile_flow(client: TestClient) -> None:
    # Register new user
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "ada@orion.ai",
            "username": "ada_orion",
            "full_name": "Ada Lovelace",
            "password": "StrongPassword123",
        },
    )
    assert reg.status_code == 201, reg.text
    reg_body = reg.json()
    assert reg_body["token_type"] == "bearer"
    assert reg_body["user"]["email"] == "ada@orion.ai"
    token = reg_body["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Duplicate email rejected
    dup = client.post(
        "/api/v1/auth/register",
        json={
            "email": "ada@orion.ai",
            "username": "other_name",
            "full_name": "Other",
            "password": "StrongPassword123",
        },
    )
    assert dup.status_code == 409

    # Login by username and by email
    login_email = client.post(
        "/api/v1/auth/login",
        json={"identifier": "ada@orion.ai", "password": "StrongPassword123"},
    )
    assert login_email.status_code == 200
    assert login_email.json()["access_token"]

    login_user = client.post(
        "/api/v1/auth/login",
        json={"identifier": "ada_orion", "password": "StrongPassword123"},
    )
    assert login_user.status_code == 200

    # Wrong password rejected
    bad_login = client.post(
        "/api/v1/auth/login",
        json={"identifier": "ada@orion.ai", "password": "WrongPassword1"},
    )
    assert bad_login.status_code == 401

    # /auth/me & profile update
    me = client.get("/api/v1/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["username"] == "ada_orion"

    upd = client.patch(
        "/api/v1/users/me",
        headers=headers,
        json={"full_name": "Ada King Lovelace"},
    )
    assert upd.status_code == 200
    assert upd.json()["full_name"] == "Ada King Lovelace"

    # Update preferences
    pref = client.put(
        "/api/v1/users/me/preferences",
        headers=headers,
        json={
            "default_narrative_style": "technical_analyst",
            "default_detail_level": "detailed",
            "preferred_chart_theme": "orion_indigo",
            "allow_ai_sample_rows": False,
            "default_forecast_horizon": 12,
            "preferences_json": {"decimal_places": 2},
        },
    )
    assert pref.status_code == 200
    assert pref.json()["default_narrative_style"] == "technical_analyst"

    # Change password
    pw_change = client.put(
        "/api/v1/users/me/password",
        headers=headers,
        json={"current_password": "StrongPassword123", "new_password": "NewStrongPassword99"},
    )
    assert pw_change.status_code == 200

    relogin = client.post(
        "/api/v1/auth/login",
        json={"identifier": "ada@orion.ai", "password": "NewStrongPassword99"},
    )
    assert relogin.status_code == 200


def test_unauthenticated_access_rejected(client: TestClient) -> None:
    resp = client.get("/api/v1/datasets")
    assert resp.status_code == 401
    body = resp.json()
    assert body["success"] is False
    assert body["error"]["code"] == "HTTP_401"


def test_cross_user_isolation(
    client: TestClient,
    auth_headers: dict[str, str],
    second_user_headers: dict[str, str],
    uploaded_retail_dataset: dict,
) -> None:
    ds_id = uploaded_retail_dataset["id"]

    # Primary user creates conversation & report
    chat_resp = client.post(
        "/api/v1/assistant/chat",
        headers=auth_headers,
        json={"dataset_id": ds_id, "question": "Summarize the dataset"},
    )
    assert chat_resp.status_code == 200
    conv_id = chat_resp.json()["conversation_id"]

    # Secondary user must NOT see or mutate primary user's dataset or conversation
    assert client.get("/api/v1/datasets", headers=second_user_headers).json()["total"] == 0
    assert client.get(f"/api/v1/datasets/{ds_id}", headers=second_user_headers).status_code == 403
    assert client.get(f"/api/v1/datasets/{ds_id}/profile", headers=second_user_headers).status_code == 403
    assert client.get(f"/api/v1/analytics/{ds_id}/statistics", headers=second_user_headers).status_code == 403
    assert client.post(
        f"/api/v1/datasets/{ds_id}/clean/preview",
        headers=second_user_headers,
        json={"operations": [{"op": "remove_duplicates"}]},
    ).status_code == 403
    assert client.delete(f"/api/v1/datasets/{ds_id}", headers=second_user_headers).status_code == 403
    assert client.get(f"/api/v1/assistant/conversations/{conv_id}", headers=second_user_headers).status_code == 403
    assert client.post(
        "/api/v1/assistant/chat",
        headers=second_user_headers,
        json={"dataset_id": ds_id, "question": "Which region has highest sales?"},
    ).status_code == 403
