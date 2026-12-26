"""Secure file validation, loading, and persistence for datasets."""

from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Tuple

import openpyxl
import pandas as pd
from fastapi import HTTPException, UploadFile, status

from app.config import get_settings
from app.utils.security import safe_resolve_path, sanitize_filename

ALLOWED_DATASET_EXTENSIONS = {".csv", ".xlsx", ".json", ".tsv"}


def validate_upload_extension(filename: str) -> str:
    """Validate file extension and return canonical format name without dot."""
    ext = Path(filename or "").suffix.lower()
    if ext not in ALLOWED_DATASET_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Unsupported file format '{ext or 'none'}'. "
                f"Supported formats: {', '.join(sorted(ALLOWED_DATASET_EXTENSIONS))}."
            ),
        )
    return ext.lstrip(".")


async def read_and_validate_upload(upload_file: UploadFile) -> Tuple[bytes, str, str]:
    """Read uploaded bytes while enforcing size limit and format sanity checks."""
    settings = get_settings()
    safe_name = sanitize_filename(upload_file.filename or "dataset.csv")
    file_format = validate_upload_extension(safe_name)

    content = await upload_file.read()
    if not content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )

    if len(content) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum allowed size of {settings.MAX_UPLOAD_SIZE_MB} MB.",
        )

    # Validate basic structural integrity based on file type.
    if file_format == "xlsx":
        # OOXML workbooks are ZIP containers starting with PK\x03\x04
        if not content.startswith(b"PK"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid XLSX file signature.",
            )
    else:
        if b"\x00" in content[:4096]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid {file_format.upper()} file: binary NUL bytes detected.",
            )

    return content, safe_name, file_format


def save_uploaded_bytes(content: bytes, user_id: int, safe_filename: str) -> Path:
    """Persist uploaded raw file bytes into user-scoped upload directory."""
    settings = get_settings()
    user_dir = safe_resolve_path(settings.upload_dir, f"user_{user_id}")
    user_dir.mkdir(parents=True, exist_ok=True)
    unique_name = f"{uuid.uuid4().hex}_{safe_filename}"
    dest = safe_resolve_path(user_dir, unique_name)
    dest.write_bytes(content)
    return dest


def save_processed_dataframe(df: pd.DataFrame, user_id: int, dataset_id: int, version_number: int) -> Path:
    """Persist a cleaned/processed DataFrame version safely under processed_dir."""
    settings = get_settings()
    user_dir = safe_resolve_path(settings.processed_dir, f"user_{user_id}")
    user_dir.mkdir(parents=True, exist_ok=True)
    filename = f"dataset_{dataset_id}_v{version_number}_{uuid.uuid4().hex[:8]}.csv"
    dest = safe_resolve_path(user_dir, filename)
    df.to_csv(dest, index=False, encoding="utf-8")
    return dest


def load_dataframe_from_path(file_path: str | Path, file_format: str) -> pd.DataFrame:
    """Load a DataFrame from CSV, TSV, XLSX, or JSON safely."""
    path = Path(file_path)
    if not path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Dataset file could not be located in storage.",
        )

    fmt = file_format.lower().lstrip(".")
    try:
        if fmt == "csv":
            df = _read_text_delimited(path, sep=",")
        elif fmt == "tsv":
            df = _read_text_delimited(path, sep="\t")
        elif fmt == "xlsx":
            # Verify workbook opens properly via openpyxl first
            wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
            wb.close()
            df = pd.read_excel(path, engine="openpyxl")
        elif fmt == "json":
            df = _read_json_dataframe(path)
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported file format '{fmt}'.",
            )
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to parse {fmt.upper()} dataset: {exc}",
        ) from exc

    if df is None or df.empty or len(df.columns) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Dataset contains no rows or columns.",
        )

    # Normalize column names to strings and strip outer whitespace while preserving uniqueness.
    cleaned_cols: list[str] = []
    seen: dict[str, int] = {}
    for idx, col in enumerate(df.columns):
        name = str(col).strip() or f"column_{idx + 1}"
        if name in seen:
            seen[name] += 1
            name = f"{name}_{seen[name]}"
        else:
            seen[name] = 0
        cleaned_cols.append(name)
    df.columns = cleaned_cols
    return df


def validate_dataframe_limits(df: pd.DataFrame) -> None:
    """Enforce configured row and column count caps."""
    settings = get_settings()
    rows, cols = df.shape
    if rows > settings.MAX_DATASET_ROWS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Dataset has {rows} rows, exceeding limit of {settings.MAX_DATASET_ROWS}.",
        )
    if cols > settings.MAX_DATASET_COLUMNS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Dataset has {cols} columns, exceeding limit of {settings.MAX_DATASET_COLUMNS}.",
        )


def _read_text_delimited(path: Path, sep: str) -> pd.DataFrame:
    last_exc: Exception | None = None
    for encoding in ("utf-8", "utf-8-sig", "latin-1"):
        try:
            return pd.read_csv(path, sep=sep, encoding=encoding)
        except UnicodeDecodeError as exc:
            last_exc = exc
            continue
    raise ValueError(f"Could not decode text file: {last_exc}")


def _read_json_dataframe(path: Path) -> pd.DataFrame:
    raw_text = path.read_text(encoding="utf-8-sig")
    try:
        parsed = json.loads(raw_text)
        if isinstance(parsed, list):
            return pd.DataFrame(parsed)
        if isinstance(parsed, dict):
            for key in ("data", "records", "rows", "items"):
                if key in parsed and isinstance(parsed[key], list):
                    return pd.DataFrame(parsed[key])
            return pd.DataFrame(parsed)
        raise ValueError("JSON root must be an array of records or an object.")
    except json.JSONDecodeError:
        return pd.read_json(path, lines=True)
