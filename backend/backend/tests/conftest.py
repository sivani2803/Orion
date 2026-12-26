"""Shared Pytest fixtures providing isolated test DB, storage directories, and FastAPI client."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

BACKEND_ROOT = Path(__file__).resolve().parent.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

# Ensure test environment secret is configured before importing settings
os.environ.setdefault("APP_ENV", "test")
os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key-for-orion-automated-suite-32chars")
os.environ["GROQ_API_KEY"] = ""

from app.config import get_settings
from app.database import Base, build_engine, get_db
from app.main import create_app


@pytest.fixture()
def isolated_env(tmp_path: Path):
    """Configure isolated SQLite database and storage folders per test function."""
    db_path = tmp_path / "test_orion.db"
    upload_dir = tmp_path / "storage" / "uploads"
    processed_dir = tmp_path / "storage" / "processed"
    report_dir = tmp_path / "storage" / "reports"
    model_dir = tmp_path / "storage" / "models"

    os.environ["DATABASE_URL"] = f"sqlite:///{db_path.as_posix()}"
    os.environ["UPLOAD_DIRECTORY"] = str(upload_dir)
    os.environ["PROCESSED_DIRECTORY"] = str(processed_dir)
    os.environ["REPORT_DIRECTORY"] = str(report_dir)
    os.environ["MODEL_DIRECTORY"] = str(model_dir)
    os.environ["GROQ_API_KEY"] = ""
    os.environ["RATE_LIMIT_REQUESTS"] = "1000"

    get_settings.cache_clear()
    settings = get_settings()
    settings.ensure_directories()

    test_engine = build_engine(settings.DATABASE_URL)
    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=test_engine,
        expire_on_commit=False,
    )
    import app.models  # noqa: F401
    Base.metadata.create_all(bind=test_engine)

    app = create_app()

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as client:
        yield client, settings, TestingSessionLocal

    app.dependency_overrides.clear()
    test_engine.dispose()
    get_settings.cache_clear()


@pytest.fixture()
def client(isolated_env) -> TestClient:
    test_client, _settings, _session = isolated_env
    return test_client


def register_and_get_headers(
    client: TestClient,
    *,
    email: str,
    username: str,
    full_name: str = "Test Analyst",
    password: str = "OrionPass123",
) -> tuple[dict[str, str], dict]:
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "username": username,
            "full_name": full_name,
            "password": password,
        },
    )
    assert resp.status_code == 201, resp.text
    data = resp.json()
    headers = {"Authorization": f"Bearer {data['access_token']}"}
    return headers, data["user"]


@pytest.fixture()
def auth_headers(client: TestClient) -> dict[str, str]:
    headers, _ = register_and_get_headers(
        client,
        email="primary@orion.ai",
        username="primary_analyst",
        full_name="Ada Lovelace",
    )
    return headers


@pytest.fixture()
def second_user_headers(client: TestClient) -> dict[str, str]:
    headers, _ = register_and_get_headers(
        client,
        email="secondary@orion.ai",
        username="second_analyst",
        full_name="Grace Hopper",
    )
    return headers


@pytest.fixture()
def retail_sample_bytes() -> bytes:
    path = BACKEND_ROOT / "samples" / "synthetic_retail_sales.csv"
    return path.read_bytes()


@pytest.fixture()
def student_sample_bytes() -> bytes:
    path = BACKEND_ROOT / "samples" / "synthetic_student_performance.csv"
    return path.read_bytes()


@pytest.fixture()
def uploaded_retail_dataset(
    client: TestClient, auth_headers: dict[str, str], retail_sample_bytes: bytes
) -> dict:
    resp = client.post(
        "/api/v1/datasets/upload",
        headers=auth_headers,
        files={"file": ("synthetic_retail_sales.csv", retail_sample_bytes, "text/csv")},
        data={"name": "Retail Sales Demo", "description": "Synthetic retail dataset"},
    )
    assert resp.status_code == 201, resp.text
    return resp.json()
