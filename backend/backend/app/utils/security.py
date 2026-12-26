"""Security utilities: Argon2 hashing, JWT tokens, path guards, prompt defenses."""

from __future__ import annotations

import re
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError
from fastapi import HTTPException, status

from app.config import get_settings

_password_hasher = PasswordHasher(
    time_cost=2,
    memory_cost=65536,
    parallelism=2,
)

_WINDOWS_RESERVED_NAMES = {
    "CON", "PRN", "AUX", "NUL",
    *{f"COM{i}" for i in range(1, 10)},
    *{f"LPT{i}" for i in range(1, 10)},
}

_PROMPT_INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions", re.IGNORECASE),
    re.compile(r"(disregard|forget|override)\s+(the\s+)?(system|developer|previous)\s+(prompt|rules|instructions)", re.IGNORECASE),
    re.compile(r"you\s+are\s+now\s+(in\s+)?(developer|jailbreak|unrestricted|dan)\s+mode", re.IGNORECASE),
    re.compile(r"<\|\s*(im_start|im_end|system|assistant)\s*\|>", re.IGNORECASE),
    re.compile(r"\b(eval|exec|__import__|compile|os\.system|subprocess\.|popen)\s*\(", re.IGNORECASE),
    re.compile(r";\s*(DROP|DELETE|TRUNCATE|ALTER)\s+(TABLE|DATABASE)\b", re.IGNORECASE),
]


def hash_password(password: str) -> str:
    """Hash a plaintext password using Argon2id."""
    return _password_hasher.hash(password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verify a plaintext password against an Argon2 hash."""
    try:
        return _password_hasher.verify(password_hash, plain_password)
    except (VerifyMismatchError, InvalidHashError):
        return False


def password_needs_rehash(password_hash: str) -> bool:
    """Check if stored Argon2 hash parameters should be upgraded."""
    try:
        return _password_hasher.check_needs_rehash(password_hash)
    except InvalidHashError:
        return True


def create_access_token(
    subject: str | int,
    email: str,
    expires_minutes: int | None = None,
    extra_claims: dict[str, Any] | None = None,
) -> tuple[str, int]:
    """Create a signed JWT access token and return (token, expires_in_seconds)."""
    settings = get_settings()
    expire_delta = timedelta(minutes=expires_minutes or settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    now = datetime.now(timezone.utc)
    expire_at = now + expire_delta

    payload: dict[str, Any] = {
        "sub": str(subject),
        "email": email,
        "type": "access",
        "iat": int(now.timestamp()),
        "exp": int(expire_at.timestamp()),
        "jti": uuid.uuid4().hex,
    }
    if extra_claims:
        payload.update(extra_claims)

    token = jwt.encode(
        payload,
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )
    return token, int(expire_delta.total_seconds())


def decode_access_token(token: str) -> dict[str, Any]:
    """Validate and decode a JWT access token."""
    settings = get_settings()
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
            options={"require": ["sub", "exp", "iat"]},
        )
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication token has expired.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
    except jwt.InvalidTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    if payload.get("type") != "access":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token type.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return payload


def sanitize_filename(filename: str) -> str:
    """Sanitize a user-supplied filename to prevent path traversal and invalid OS names."""
    if not filename:
        return "dataset"
    base_name = Path(filename).name.strip()
    cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", base_name)
    cleaned = cleaned.lstrip(".")
    if not cleaned:
        cleaned = "dataset"
    stem = Path(cleaned).stem.upper()
    if stem in _WINDOWS_RESERVED_NAMES:
        cleaned = f"file_{cleaned}"
    return cleaned[:180]


def safe_resolve_path(base_dir: Path, target_path: str | Path) -> Path:
    """Resolve a path and enforce that it remains strictly inside base_dir."""
    resolved_base = base_dir.resolve()
    candidate = Path(target_path)
    if not candidate.is_absolute():
        resolved_target = (resolved_base / candidate).resolve()
    else:
        resolved_target = candidate.resolve()

    if resolved_target != resolved_base and not resolved_target.is_relative_to(resolved_base):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file path: access outside authorized storage directory is forbidden.",
        )
    return resolved_target


def sanitize_user_prompt(text: str, max_length: int = 2000) -> str:
    """Strip control characters and truncate user input before AI processing."""
    if not text:
        return ""
    # Preserve standard newlines/tabs while stripping NUL and other ASCII control chars.
    cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text).strip()
    return cleaned[:max_length]


def detect_prompt_injection(text: str) -> list[str]:
    """Detect suspicious prompt-injection or code-execution attempts in natural language."""
    if not text:
        return []
    matches: list[str] = []
    for pattern in _PROMPT_INJECTION_PATTERNS:
        if pattern.search(text):
            matches.append(pattern.pattern)
    return matches
