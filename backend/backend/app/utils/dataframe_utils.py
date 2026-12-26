"""DataFrame inspection, type inference, and JSON serialization utilities."""

from __future__ import annotations

import math
import re
import warnings
from datetime import date, datetime
from typing import Any

import numpy as np
import pandas as pd

PLACEHOLDER_MISSING_TOKENS = {
    "", "na", "n/a", "null", "none", "nan", "nil", "-", "--", "?", "unknown", "missing"
}

BOOLEAN_TRUE_TOKENS = {"true", "yes", "y", "1", "t"}
BOOLEAN_FALSE_TOKENS = {"false", "no", "n", "0", "f"}

IDENTIFIER_NAME_PATTERN = re.compile(
    r"(^id$|_id$|^uuid$|^guid$|_uuid$|_code$|^code$|^sku$|^ssn$|^index$|^row_num$)",
    re.IGNORECASE,
)


def make_json_safe(value: Any) -> Any:
    """Recursively convert NumPy/Pandas scalars and NaN/Inf values into JSON-safe Python primitives."""
    if value is None:
        return None
    if isinstance(value, bool):
        return value
    if isinstance(value, (np.bool_,)):
        return bool(value)
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (int,)) and not isinstance(value, bool):
        return value
    if isinstance(value, (float, np.floating)):
        fval = float(value)
        if math.isnan(fval) or math.isinf(fval):
            return None
        return fval
    if isinstance(value, (pd.Timestamp, datetime, date)):
        try:
            if pd.isna(value):
                return None
        except Exception:
            pass
        return value.isoformat()
    if isinstance(value, np.ndarray):
        return [make_json_safe(item) for item in value.tolist()]
    if isinstance(value, pd.Series):
        return [make_json_safe(item) for item in value.tolist()]
    if isinstance(value, dict):
        return {str(k): make_json_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [make_json_safe(item) for item in value]
    try:
        if pd.isna(value):
            return None
    except Exception:
        pass
    if isinstance(value, str):
        return value
    return str(value)


def dataframe_to_records(df: pd.DataFrame) -> list[dict[str, Any]]:
    """Convert a DataFrame into a list of JSON-safe dictionaries."""
    if df.empty:
        return []
    records = df.to_dict(orient="records")
    return [make_json_safe(row) for row in records]


def is_date_like_series(series: pd.Series) -> tuple[bool, pd.Series | None]:
    """Heuristically check whether an object/string series represents parseable dates."""
    if pd.api.types.is_datetime64_any_dtype(series):
        return True, series

    if not (pd.api.types.is_object_dtype(series) or pd.api.types.is_string_dtype(series)):
        return False, None

    non_null = series.dropna().astype(str).str.strip()
    non_null = non_null[non_null != ""]
    if len(non_null) == 0:
        return False, None

    # Reject pure numeric strings such as "2024" or "12345" unless formatted with separators.
    sample = non_null.head(200)
    has_date_syntax = sample.str.contains(r"[-/:T\s]", regex=True).mean()
    if has_date_syntax < 0.6:
        return False, None

    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        parsed = pd.to_datetime(sample, errors="coerce")
    success_ratio = parsed.notna().mean()
    if success_ratio >= 0.8:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            full_parsed = pd.to_datetime(series, errors="coerce")
        return True, full_parsed
    return False, None


def infer_column_semantic_type(series: pd.Series, col_name: str) -> str:
    """Classify a column into one of: numerical, categorical, boolean, datetime."""
    if pd.api.types.is_bool_dtype(series):
        return "boolean"

    if pd.api.types.is_datetime64_any_dtype(series):
        return "datetime"

    non_null = series.dropna()
    if len(non_null) == 0:
        return "categorical"

    # Check string-encoded booleans
    if pd.api.types.is_object_dtype(series) or pd.api.types.is_string_dtype(series):
        lowered_unique = {str(v).strip().lower() for v in non_null.unique()[:20]}
        valid_bool_tokens = BOOLEAN_TRUE_TOKENS | BOOLEAN_FALSE_TOKENS
        if lowered_unique and lowered_unique.issubset(valid_bool_tokens) and len(lowered_unique) <= 2:
            # Avoid classifying numeric "0"/"1" strings unless explicitly named like a flag or true/false/yes/no
            if not lowered_unique.issubset({"0", "1"}):
                return "boolean"

    if pd.api.types.is_numeric_dtype(series):
        unique_vals = set(non_null.unique().tolist())
        if unique_vals.issubset({0, 1, 0.0, 1.0}) and re.search(
            r"^(is_|has_|flag|active|churn|survived|passed|target|default)", col_name, re.IGNORECASE
        ):
            return "boolean"
        return "numerical"

    date_ok, _ = is_date_like_series(series)
    if date_ok:
        return "datetime"

    return "categorical"


def is_identifier_candidate(series: pd.Series, col_name: str, semantic_type: str) -> bool:
    """Determine if a column likely acts as a record identifier rather than an analytical feature."""
    if semantic_type == "boolean":
        return False

    non_null = series.dropna()
    n_valid = len(non_null)
    if n_valid < 5:
        return False

    unique_ratio = non_null.nunique(dropna=True) / n_valid
    name_matches = bool(IDENTIFIER_NAME_PATTERN.search(col_name.strip()))

    if name_matches and unique_ratio >= 0.85:
        return True

    if semantic_type == "categorical" and unique_ratio >= 0.98 and n_valid >= 20:
        # Exclude free-text or long descriptive sentences? Still usually unique identifiers/emails/names.
        avg_len = non_null.astype(str).str.len().mean()
        if avg_len <= 40:
            return True

    if pd.api.types.is_integer_dtype(series) and unique_ratio == 1.0 and n_valid >= 15:
        if series.is_monotonic_increasing or name_matches:
            return True

    return False


def analyze_column_quality_issues(
    series: pd.Series,
    semantic_type: str,
) -> dict[str, Any]:
    """Detect missing tokens, invalid values, and inconsistent categorical formatting."""
    invalid_count = 0
    inconsistent_categories: list[str] = []
    notes: list[str] = []

    if pd.api.types.is_object_dtype(series) or pd.api.types.is_string_dtype(series):
        str_vals = series.dropna().astype(str)
        stripped = str_vals.str.strip()

        # Placeholder missing tokens encoded as text (e.g. "N/A", "?", "unknown")
        placeholder_mask = stripped.str.lower().isin(PLACEHOLDER_MISSING_TOKENS)
        placeholder_count = int(placeholder_mask.sum())
        if placeholder_count > 0:
            invalid_count += placeholder_count
            notes.append(f"{placeholder_count} placeholder string(s) detected (e.g., N/A, unknown, -).")

        if semantic_type == "numerical":
            coerced = pd.to_numeric(stripped, errors="coerce")
            bad_num = int((coerced.isna() & ~placeholder_mask).sum())
            if bad_num > 0:
                invalid_count += bad_num
                notes.append(f"{bad_num} non-numeric value(s) in numerical context.")
        elif semantic_type == "datetime":
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", UserWarning)
                coerced_dt = pd.to_datetime(stripped, errors="coerce")
            bad_dt = int((coerced_dt.isna() & ~placeholder_mask).sum())
            if bad_dt > 0:
                invalid_count += bad_dt
                notes.append(f"{bad_dt} unparseable date string(s).")
        elif semantic_type == "categorical":
            # Check leading/trailing whitespace or case-folding collisions
            ws_issues = int((str_vals != stripped).sum())
            if ws_issues > 0:
                notes.append(f"{ws_issues} value(s) contain leading or trailing whitespace.")

            valid_cats = stripped[~placeholder_mask]
            if not valid_cats.empty and valid_cats.nunique() <= 200:
                lower_groups: dict[str, set[str]] = {}
                for val in valid_cats.unique():
                    key = val.lower()
                    lower_groups.setdefault(key, set()).add(val)
                for _key, variants in lower_groups.items():
                    if len(variants) > 1:
                        inconsistent_categories.extend(sorted(variants))
                if inconsistent_categories:
                    notes.append(
                        f"Case inconsistencies found across values: {', '.join(inconsistent_categories[:8])}."
                    )

    elif pd.api.types.is_numeric_dtype(series):
        inf_count = int(np.isinf(series.dropna().to_numpy(dtype=float, na_value=np.nan)).sum())
        if inf_count > 0:
            invalid_count += inf_count
            notes.append(f"{inf_count} infinite value(s) detected.")

    return {
        "invalid_count": invalid_count,
        "inconsistent_categories": sorted(set(inconsistent_categories)),
        "notes": notes,
    }


def apply_parsed_datetime_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Return a copy where recognizable date-string columns are parsed as datetime64."""
    result = df.copy()
    for col in result.columns:
        if pd.api.types.is_datetime64_any_dtype(result[col]):
            continue
        ok, parsed = is_date_like_series(result[col])
        if ok and parsed is not None:
            result[col] = parsed
    return result
