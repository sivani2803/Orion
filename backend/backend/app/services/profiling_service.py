"""Automated dataset profiling, quality scoring, and cleaning recommendations."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from app.utils.dataframe_utils import (
    analyze_column_quality_issues,
    apply_parsed_datetime_columns,
    infer_column_semantic_type,
    is_identifier_candidate,
    make_json_safe,
)


class ProfilingService:
    """Profiles DataFrames for schema, quality assessment, descriptive stats, and cleaning advice."""

    def profile_dataframe(self, df: pd.DataFrame) -> dict[str, Any]:
        """Compute complete schema, column stats, quality score, and cleaning recommendations."""
        rows, cols = df.shape
        total_cells = max(1, rows * cols)
        parsed_df = apply_parsed_datetime_columns(df)

        column_records: list[dict[str, Any]] = []
        type_summary: dict[str, list[str]] = {
            "numerical": [],
            "categorical": [],
            "boolean": [],
            "datetime": [],
        }
        identifier_columns: list[str] = []

        total_missing = 0
        total_invalid = 0
        columns_with_inconsistencies = 0
        whitespace_or_case_cols: list[str] = []
        date_string_cols: list[str] = []
        skewed_numeric_cols: list[str] = []
        symmetric_numeric_cols: list[str] = []
        missing_categorical_cols: list[str] = []
        outlier_candidate_cols: list[str] = []

        numeric_stats_map: dict[str, Any] = {}
        categorical_stats_map: dict[str, Any] = {}
        datetime_stats_map: dict[str, Any] = {}

        for idx, col in enumerate(df.columns):
            raw_series = df[col]
            semantic_type = infer_column_semantic_type(raw_series, col)
            type_summary.setdefault(semantic_type, []).append(col)

            if semantic_type == "datetime" and not pd.api.types.is_datetime64_any_dtype(raw_series):
                date_string_cols.append(col)

            missing_count = int(raw_series.isna().sum())
            total_missing += missing_count
            missing_pct = round((missing_count / rows) * 100.0, 2) if rows > 0 else 0.0
            unique_count = int(raw_series.nunique(dropna=True))
            is_id = is_identifier_candidate(raw_series, col, semantic_type)
            if is_id:
                identifier_columns.append(col)

            quality_issues = analyze_column_quality_issues(raw_series, semantic_type)
            invalid_count = int(quality_issues["invalid_count"])
            total_invalid += invalid_count
            inconsistent_vals = quality_issues["inconsistent_categories"]
            notes = quality_issues["notes"]
            if inconsistent_vals or any("whitespace" in n.lower() for n in notes):
                columns_with_inconsistencies += 1
                whitespace_or_case_cols.append(col)

            col_stats = self._compute_column_stats(
                parsed_df[col] if semantic_type == "datetime" else raw_series,
                semantic_type,
            )

            if semantic_type == "numerical":
                numeric_stats_map[col] = col_stats
                if missing_count > 0:
                    skew_val = col_stats.get("skewness")
                    if skew_val is not None and abs(skew_val) >= 1.0:
                        skewed_numeric_cols.append(col)
                    else:
                        symmetric_numeric_cols.append(col)
                if col_stats.get("iqr_outlier_count", 0) > 0 and not is_id:
                    outlier_candidate_cols.append(col)
            elif semantic_type in ("categorical", "boolean"):
                categorical_stats_map[col] = col_stats
                if missing_count > 0:
                    missing_categorical_cols.append(col)
            elif semantic_type == "datetime":
                datetime_stats_map[col] = col_stats

            column_records.append(
                {
                    "column_name": col,
                    "position": idx,
                    "raw_dtype": str(raw_series.dtype),
                    "semantic_type": semantic_type,
                    "unique_count": unique_count,
                    "missing_count": missing_count,
                    "missing_percentage": missing_pct,
                    "is_identifier": is_id,
                    "invalid_count": invalid_count,
                    "inconsistent_values_json": make_json_safe(inconsistent_vals),
                    "stats_json": make_json_safe({**col_stats, "quality_notes": notes}),
                }
            )

        duplicate_count = int(df.duplicated().sum())
        duplicate_pct = round((duplicate_count / rows) * 100.0, 2) if rows > 0 else 0.0

        quality_assessment = self._compute_quality_score(
            rows=rows,
            cols=cols,
            total_cells=total_cells,
            total_missing=total_missing,
            duplicate_count=duplicate_count,
            total_invalid=total_invalid,
            columns_with_inconsistencies=columns_with_inconsistencies,
        )

        recommendations = self._build_cleaning_recommendations(
            duplicate_count=duplicate_count,
            whitespace_or_case_cols=whitespace_or_case_cols,
            date_string_cols=date_string_cols,
            skewed_numeric_cols=skewed_numeric_cols,
            symmetric_numeric_cols=symmetric_numeric_cols,
            missing_categorical_cols=missing_categorical_cols,
            outlier_candidate_cols=outlier_candidate_cols,
            total_invalid=total_invalid,
        )

        profile_summary = {
            "dimensions": {"rows": rows, "columns": cols, "total_cells": rows * cols},
            "column_type_summary": type_summary,
            "duplicate_records": {
                "duplicate_rows": duplicate_count,
                "duplicate_percentage": duplicate_pct,
            },
            "missing_summary": {
                "total_missing_cells": total_missing,
                "missing_cell_percentage": round((total_missing / total_cells) * 100.0, 2),
                "columns_with_missing": [
                    c["column_name"] for c in column_records if c["missing_count"] > 0
                ],
            },
            "identifier_columns": identifier_columns,
            "quality_assessment": quality_assessment,
            "descriptive_statistics": make_json_safe(
                {
                    "numerical": numeric_stats_map,
                    "categorical": categorical_stats_map,
                    "datetime": datetime_stats_map,
                }
            ),
            "cleaning_recommendations": recommendations,
        }

        return {
            "profile_summary": make_json_safe(profile_summary),
            "column_records": column_records,
            "quality_score": quality_assessment["overall_score"],
        }

    def _compute_column_stats(self, series: pd.Series, semantic_type: str) -> dict[str, Any]:
        non_null = series.dropna()
        count = int(len(non_null))
        if count == 0:
            return {"count": 0}

        if semantic_type == "numerical":
            numeric = pd.to_numeric(non_null, errors="coerce").dropna()
            numeric = numeric[np.isfinite(numeric)]
            if numeric.empty:
                return {"count": 0}
            q25 = float(numeric.quantile(0.25))
            q50 = float(numeric.quantile(0.50))
            q75 = float(numeric.quantile(0.75))
            iqr = q75 - q25
            lower_fence = q25 - 1.5 * iqr
            upper_fence = q75 + 1.5 * iqr
            outlier_count = int(((numeric < lower_fence) | (numeric > upper_fence)).sum()) if iqr > 0 else 0
            modes = numeric.mode()
            mode_val = float(modes.iloc[0]) if not modes.empty else None
            std_val = float(numeric.std(ddof=1)) if len(numeric) > 1 else 0.0
            var_val = float(numeric.var(ddof=1)) if len(numeric) > 1 else 0.0
            skew_val = float(numeric.skew()) if len(numeric) > 2 and std_val > 0 else 0.0
            kurt_val = float(numeric.kurt()) if len(numeric) > 3 and std_val > 0 else 0.0
            return {
                "count": int(len(numeric)),
                "mean": round(float(numeric.mean()), 4),
                "median": round(q50, 4),
                "mode": round(mode_val, 4) if mode_val is not None else None,
                "std": round(std_val, 4),
                "variance": round(var_val, 4),
                "min": round(float(numeric.min()), 4),
                "max": round(float(numeric.max()), 4),
                "range": round(float(numeric.max() - numeric.min()), 4),
                "q25": round(q25, 4),
                "q75": round(q75, 4),
                "iqr": round(iqr, 4),
                "skewness": round(skew_val, 4),
                "kurtosis": round(kurt_val, 4),
                "iqr_outlier_count": outlier_count,
            }

        if semantic_type == "datetime":
            dt = pd.to_datetime(non_null, errors="coerce").dropna()
            if dt.empty:
                return {"count": 0}
            min_dt = dt.min()
            max_dt = dt.max()
            span_days = int((max_dt - min_dt).days)
            return {
                "count": int(len(dt)),
                "min_date": min_dt.isoformat(),
                "max_date": max_dt.isoformat(),
                "span_days": span_days,
            }

        # Categorical or boolean
        vc = non_null.astype(str).str.strip().value_counts()
        top_val = str(vc.index[0]) if not vc.empty else None
        top_freq = int(vc.iloc[0]) if not vc.empty else 0
        top_values = [
            {
                "value": str(k),
                "count": int(v),
                "percentage": round((int(v) / count) * 100.0, 2),
            }
            for k, v in vc.head(10).items()
        ]
        return {
            "count": count,
            "unique": int(non_null.nunique()),
            "top": top_val,
            "top_frequency": top_freq,
            "top_values": top_values,
        }

    def _compute_quality_score(
        self,
        *,
        rows: int,
        cols: int,
        total_cells: int,
        total_missing: int,
        duplicate_count: int,
        total_invalid: int,
        columns_with_inconsistencies: int,
    ) -> dict[str, Any]:
        missing_ratio = total_missing / total_cells
        completeness_score = max(0.0, round(100.0 * (1.0 - missing_ratio), 2))

        dup_ratio = (duplicate_count / rows) if rows > 0 else 0.0
        uniqueness_score = max(0.0, round(100.0 * (1.0 - dup_ratio), 2))

        inconsistent_ratio = (columns_with_inconsistencies / cols) if cols > 0 else 0.0
        consistency_score = max(0.0, round(100.0 * (1.0 - inconsistent_ratio * 0.5), 2))

        invalid_ratio = total_invalid / total_cells
        validity_score = max(0.0, round(100.0 * (1.0 - min(1.0, invalid_ratio * 5.0)), 2))

        overall = round(
            0.40 * completeness_score
            + 0.20 * uniqueness_score
            + 0.20 * consistency_score
            + 0.20 * validity_score,
            2,
        )

        if overall >= 90:
            grade = "A"
        elif overall >= 80:
            grade = "B"
        elif overall >= 70:
            grade = "C"
        elif overall >= 60:
            grade = "D"
        else:
            grade = "F"

        deductions: list[str] = []
        if total_missing > 0:
            deductions.append(
                f"{total_missing} missing cell(s) ({round(missing_ratio * 100, 2)}% of dataset) reduced completeness."
            )
        if duplicate_count > 0:
            deductions.append(
                f"{duplicate_count} duplicate row(s) ({round(dup_ratio * 100, 2)}% of rows) reduced uniqueness."
            )
        if columns_with_inconsistencies > 0:
            deductions.append(
                f"{columns_with_inconsistencies} column(s) have whitespace or case inconsistencies."
            )
        if total_invalid > 0:
            deductions.append(
                f"{total_invalid} placeholder, unparseable, or infinite value(s) reduced validity."
            )

        if not deductions:
            explanation = (
                "Dataset achieved a high quality score with no missing cells, "
                "no exact duplicate rows, and consistent column formatting."
            )
        else:
            explanation = (
                f"Overall quality score is {overall}/100 (Grade {grade}), weighted across "
                "completeness (40%), uniqueness (20%), consistency (20%), and validity (20%). "
                + " ".join(deductions)
            )

        return {
            "overall_score": overall,
            "grade": grade,
            "completeness_score": completeness_score,
            "uniqueness_score": uniqueness_score,
            "consistency_score": consistency_score,
            "validity_score": validity_score,
            "explanation": explanation,
            "deductions": deductions,
        }

    def _build_cleaning_recommendations(
        self,
        *,
        duplicate_count: int,
        whitespace_or_case_cols: list[str],
        date_string_cols: list[str],
        skewed_numeric_cols: list[str],
        symmetric_numeric_cols: list[str],
        missing_categorical_cols: list[str],
        outlier_candidate_cols: list[str],
        total_invalid: int,
    ) -> list[dict[str, Any]]:
        recs: list[dict[str, Any]] = []
        if duplicate_count > 0:
            recs.append(
                {
                    "priority": "high",
                    "op": "remove_duplicates",
                    "columns": None,
                    "params": {"keep": "first"},
                    "reason": f"Detected {duplicate_count} exact duplicate row(s) that can skew aggregations.",
                }
            )
        if whitespace_or_case_cols or total_invalid > 0:
            recs.append(
                {
                    "priority": "high",
                    "op": "trim_whitespace",
                    "columns": whitespace_or_case_cols or None,
                    "params": {"replace_placeholders": True},
                    "reason": "Trim outer whitespace and convert placeholder strings (N/A, unknown, -) to proper nulls.",
                }
            )
            if whitespace_or_case_cols:
                recs.append(
                    {
                        "priority": "medium",
                        "op": "normalize_categorical",
                        "columns": whitespace_or_case_cols,
                        "params": {"case": "title", "strip_whitespace": True},
                        "reason": f"Standardize inconsistent capitalization in {', '.join(whitespace_or_case_cols[:5])}.",
                    }
                )
        if date_string_cols:
            recs.append(
                {
                    "priority": "medium",
                    "op": "normalize_dates",
                    "columns": date_string_cols,
                    "params": {"date_format": "%Y-%m-%d"},
                    "reason": f"Parse and standardize date formatting for {', '.join(date_string_cols)}.",
                }
            )
        if skewed_numeric_cols:
            recs.append(
                {
                    "priority": "high",
                    "op": "impute_median",
                    "columns": skewed_numeric_cols,
                    "params": {},
                    "reason": f"Use median imputation for skewed numerical column(s): {', '.join(skewed_numeric_cols)}.",
                }
            )
        if symmetric_numeric_cols:
            recs.append(
                {
                    "priority": "medium",
                    "op": "impute_mean",
                    "columns": symmetric_numeric_cols,
                    "params": {},
                    "reason": f"Use mean imputation for roughly symmetric numerical column(s): {', '.join(symmetric_numeric_cols)}.",
                }
            )
        if missing_categorical_cols:
            recs.append(
                {
                    "priority": "medium",
                    "op": "impute_mode",
                    "columns": missing_categorical_cols,
                    "params": {},
                    "reason": f"Fill missing categorical values using mode for: {', '.join(missing_categorical_cols)}.",
                }
            )
        if outlier_candidate_cols:
            recs.append(
                {
                    "priority": "low",
                    "op": "treat_outliers",
                    "columns": outlier_candidate_cols,
                    "params": {"method": "iqr", "action": "clip", "threshold": 1.5},
                    "reason": f"IQR-based extreme values detected in {', '.join(outlier_candidate_cols)}; consider Winsorization/clipping if non-genuine.",
                }
            )
        return recs
