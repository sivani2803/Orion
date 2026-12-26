"""Persistent model artifact storage and safe loading for trained ML models."""

from __future__ import annotations

import uuid
from pathlib import Path
from typing import Any

import joblib
from fastapi import HTTPException, status

from app.config import get_settings
from app.utils.security import safe_resolve_path


class ModelRegistry:
    """Saves and loads joblib model bundles strictly inside user-scoped storage directories."""

    def save_artifact(
        self,
        *,
        user_id: int,
        dataset_id: int,
        task_type: str,
        algorithm: str,
        payload: dict[str, Any],
    ) -> Path:
        settings = get_settings()
        user_dir = safe_resolve_path(settings.model_dir, f"user_{user_id}")
        user_dir.mkdir(parents=True, exist_ok=True)
        filename = f"model_ds{dataset_id}_{task_type}_{algorithm}_{uuid.uuid4().hex[:8]}.joblib"
        dest = safe_resolve_path(user_dir, filename)
        joblib.dump(payload, dest)
        return dest

    def load_artifact(self, *, user_id: int, artifact_path: str) -> dict[str, Any]:
        settings = get_settings()
        user_dir = safe_resolve_path(settings.model_dir, f"user_{user_id}")
        resolved = safe_resolve_path(user_dir, artifact_path)
        if not resolved.exists():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Trained model artifact file could not be found in storage.",
            )
        return joblib.load(resolved)

    def delete_artifact(self, *, user_id: int, artifact_path: str) -> None:
        settings = get_settings()
        try:
            user_dir = safe_resolve_path(settings.model_dir, f"user_{user_id}")
            resolved = safe_resolve_path(user_dir, artifact_path)
            if resolved.exists():
                resolved.unlink(missing_ok=True)
        except Exception:
            pass
