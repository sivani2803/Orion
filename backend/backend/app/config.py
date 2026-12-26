"""Application configuration and environment settings for ORION."""

from __future__ import annotations

import secrets
import warnings
from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent

# Known Groq chat models and their structured-output capabilities.
SUPPORTED_GROQ_MODELS: dict[str, dict[str, object]] = {
    "llama-3.3-70b-versatile": {
        "json_object": True,
        "json_schema": False,
        "max_context": 131072,
        "recommended": True,
    },
    "llama-3.1-8b-instant": {
        "json_object": True,
        "json_schema": False,
        "max_context": 131072,
        "recommended": True,
    },
    "meta-llama/llama-4-scout-17b-16e-instruct": {
        "json_object": True,
        "json_schema": True,
        "max_context": 131072,
        "recommended": True,
    },
    "meta-llama/llama-4-maverick-17b-128e-instruct": {
        "json_object": True,
        "json_schema": True,
        "max_context": 131072,
        "recommended": True,
    },
    "openai/gpt-oss-120b": {
        "json_object": True,
        "json_schema": True,
        "max_context": 131072,
        "recommended": True,
    },
    "openai/gpt-oss-20b": {
        "json_object": True,
        "json_schema": True,
        "max_context": 131072,
        "recommended": True,
    },
    "qwen/qwen3-32b": {
        "json_object": True,
        "json_schema": True,
        "max_context": 131072,
        "recommended": False,
    },
    "gemma2-9b-it": {
        "json_object": True,
        "json_schema": False,
        "max_context": 8192,
        "recommended": False,
    },
    "mixtral-8x7b-32768": {
        "json_object": True,
        "json_schema": False,
        "max_context": 32768,
        "recommended": False,
    },
}

UNSUPPORTED_GROQ_PREFIXES = ("whisper", "distil-whisper", "playai-tts", "llama-guard")


class Settings(BaseSettings):
    """Centralized configuration loaded from environment variables and .env."""

    model_config = SettingsConfigDict(
        env_file=str(BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    APP_NAME: str = "ORION"
    APP_VERSION: str = "1.0.0"
    APP_TAGLINE: str = "Connecting the dots. Revealing the unseen."
    APP_ENV: str = "development"

    HOST: str = "127.0.0.1"
    PORT: int = 8000

    DATABASE_URL: str = f"sqlite:///{(BACKEND_DIR / 'orion.db').as_posix()}"

    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "llama-3.3-70b-versatile"
    GROQ_TIMEOUT_SECONDS: int = 30
    GROQ_ALLOW_SAMPLE_ROWS: bool = False

    JWT_SECRET_KEY: str = ""
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    MAX_UPLOAD_SIZE_MB: int = 20
    MAX_DATASET_ROWS: int = 100000
    MAX_DATASET_COLUMNS: int = 100

    UPLOAD_DIRECTORY: str = "storage/uploads"
    PROCESSED_DIRECTORY: str = "storage/processed"
    REPORT_DIRECTORY: str = "storage/reports"
    MODEL_DIRECTORY: str = "storage/models"
    AUDIO_DIRECTORY: str = "storage/audio"

    VOICE_PROVIDER: str = "auto"
    AZURE_SPEECH_KEY: str = ""
    AZURE_SPEECH_REGION: str = ""
    ELEVENLABS_API_KEY: str = ""
    VOICE_MAX_TEXT_LENGTH: int = 8000
    VOICE_MAX_FILE_SIZE_MB: int = 25

    CORS_ORIGINS: str = (
        "http://localhost:3000,http://127.0.0.1:3000,"
        "http://localhost:5173,http://127.0.0.1:5173"
    )
    RATE_LIMIT_REQUESTS: int = 120
    RATE_LIMIT_WINDOW_SECONDS: int = 60
    REQUEST_TIMEOUT_SECONDS: int = 120

    LOG_LEVEL: str = "INFO"

    @field_validator("GROQ_MODEL")
    @classmethod
    def validate_groq_model(cls, value: str) -> str:
        cleaned = (value or "").strip()
        if not cleaned:
            return "llama-3.3-70b-versatile"
        lowered = cleaned.lower()
        if lowered.startswith(UNSUPPORTED_GROQ_PREFIXES):
            raise ValueError(
                f"GROQ_MODEL '{cleaned}' is not a text/JSON structured-output chat model."
            )
        return cleaned

    @model_validator(mode="after")
    def validate_security_and_paths(self) -> "Settings":
        env_lower = self.APP_ENV.lower().strip()
        if not self.JWT_SECRET_KEY or not self.JWT_SECRET_KEY.strip():
            if env_lower == "production":
                raise ValueError(
                    "JWT_SECRET_KEY must be explicitly configured in production. "
                    "Generate one with: python -c \"import secrets; print(secrets.token_urlsafe(64))\""
                )
            # Ephemeral per-process secret for local development / testing without hardcoding credentials.
            self.JWT_SECRET_KEY = secrets.token_urlsafe(64)
            warnings.warn(
                "JWT_SECRET_KEY is not set; using an ephemeral runtime key. "
                "Set JWT_SECRET_KEY in .env for persistent sessions across restarts.",
                stacklevel=2,
            )
        elif len(self.JWT_SECRET_KEY.strip()) < 32 and env_lower == "production":
            raise ValueError("JWT_SECRET_KEY must be at least 32 characters in production.")

        if self.JWT_ALGORITHM not in {"HS256", "HS384", "HS512"}:
            raise ValueError("JWT_ALGORITHM must be one of HS256, HS384, HS512.")

        return self

    @property
    def cors_origins_list(self) -> List[str]:
        origins = [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]
        return origins or ["*"]

    @property
    def max_upload_bytes(self) -> int:
        return self.MAX_UPLOAD_SIZE_MB * 1024 * 1024

    @property
    def upload_dir(self) -> Path:
        return self._resolve_dir(self.UPLOAD_DIRECTORY)

    @property
    def processed_dir(self) -> Path:
        return self._resolve_dir(self.PROCESSED_DIRECTORY)

    @property
    def report_dir(self) -> Path:
        return self._resolve_dir(self.REPORT_DIRECTORY)

    @property
    def model_dir(self) -> Path:
        return self._resolve_dir(self.MODEL_DIRECTORY)

    @property
    def audio_dir(self) -> Path:
        return self._resolve_dir(self.AUDIO_DIRECTORY)

    @property
    def groq_model_capabilities(self) -> dict[str, object]:
        caps = SUPPORTED_GROQ_MODELS.get(self.GROQ_MODEL)
        if caps is not None:
            return {"model": self.GROQ_MODEL, "known": True, **caps}
        return {
            "model": self.GROQ_MODEL,
            "known": False,
            "json_object": True,
            "json_schema": False,
            "max_context": 32768,
            "recommended": False,
        }

    def ensure_directories(self) -> None:
        for directory in (
            self.upload_dir,
            self.processed_dir,
            self.report_dir,
            self.model_dir,
            self.audio_dir,
        ):
            directory.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _resolve_dir(path_str: str) -> Path:
        path = Path(path_str)
        if not path.is_absolute():
            path = (BACKEND_DIR / path).resolve()
        return path


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached Settings instance and ensure storage directories exist."""
    settings = Settings()
    settings.ensure_directories()
    return settings
