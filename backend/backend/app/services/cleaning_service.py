"""Configurable data cleaning and preprocessing pipeline service."""

from __future__ import annotations

import warnings
from typing import Any

import numpy as np
import pandas as pd
from fastapi import HTTPException, status
from sklearn.preprocessing import LabelEncoder, MinMaxScaler, RobustScaler, StandardScaler
from sqlalchemy.orm import Session

from app.models.user import User
from app.repositories.dataset_repository import DatasetRepository
from app.schemas.cleaning import (
    CleaningApplyResponse,
    CleaningHistoryItem,
    CleaningOperation,
    CleaningPipelineRequest,
    CleaningPreviewResponse,
)
from app.services.profiling_service import ProfilingService
from app.utils.dataframe_utils import (
    PLACEHOLDER_MISSING_TOKENS,
    dataframe_to_records,
    make_json_safe,
)
from app.utils.file_utils import load_dataframe_from_path, save_processed_dataframe


class CleaningService:
    """Executes previewable, versioned cleaning pipelines without mutating original uploads."""

    def __init__(
        self,
        dataset_repo: DatasetRepository | None = None,
        profiling_service: ProfilingService | None = None,
    ) -> None:
        self.dataset_repo = dataset_repo or DatasetRepository()
        self.profiling_service = profiling_service or ProfilingService()

    def get_recommendations(
        self,
        db: Session,
        user: User,
        dataset_id: int,
        version_id: int | None = None,
    ) -> list[dict[str, Any]]:
        dataset = self.dataset_repo.get_owned_dataset(db, dataset_id, user.id)
        version = self.dataset_repo.get_version(db, dataset, version_id)
        profile = version.profile_json or {}
        if "cleaning_recommendations" in profile:
            return profile["cleaning_recommendations"]
        df = load_dataframe_from_path(version.file_path, version.file_format)
        return self.profiling_service.profile_dataframe(df)["profile_summary"]["cleaning_recommendations"]

    def preview_cleaning(
        self,
        db: Session,
        user: User,
        dataset_id: int,
        payload: CleaningPipelineRequest,
    ) -> CleaningPreviewResponse:
        dataset = self.dataset_repo.get_owned_dataset(db, dataset_id, user.id)
        version = self.dataset_repo.get_version(db, dataset, payload.version_id)
        df_before = load_dataframe_from_path(version.file_path, version.file_format)

        df_after, op_reports = self._execute_pipeline(df_before, payload.operations)
        if df_after.empty or len(df_after.columns) == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cleaning operations would leave the dataset empty.",
            )

        after_profile = self.profiling_service.profile_dataframe(df_after)
        return CleaningPreviewResponse(
            dataset_id=dataset.id,
            source_version_id=version.id,
            source_version_number=version.version_number,
            rows_before=int(df_before.shape[0]),
            rows_after=int(df_after.shape[0]),
            columns_before=int(df_before.shape[1]),
            columns_after=int(df_after.shape[1]),
            quality_score_before=version.quality_score,
            quality_score_after=float(after_profile["quality_score"]),
            columns_list_after=list(df_after.columns),
            operation_reports=make_json_safe(op_reports),
            sample_rows_before=dataframe_to_records(df_before.head(10)),
            sample_rows_after=dataframe_to_records(df_after.head(10)),
        )

    def apply_cleaning(
        self,
        db: Session,
        user: User,
        dataset_id: int,
        payload: CleaningPipelineRequest,
    ) -> CleaningApplyResponse:
        dataset = self.dataset_repo.get_owned_dataset(db, dataset_id, user.id)
        source_version = self.dataset_repo.get_version(db, dataset, payload.version_id)
        df_before = load_dataframe_from_path(source_version.file_path, source_version.file_format)

        df_after, op_reports = self._execute_pipeline(df_before, payload.operations)
        if df_after.empty or len(df_after.columns) == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cleaning operations resulted in an empty dataset; aborted.",
            )

        next_ver_num = self.dataset_repo.get_next_version_number(db, dataset.id)
        processed_path = save_processed_dataframe(df_after, user.id, dataset.id, next_ver_num)
        profiled = self.profiling_service.profile_dataframe(df_after)

        summary_note = payload.summary_note.strip() or (
            f"Applied {len(payload.operations)} cleaning step(s) from v{source_version.version_number}"
        )

        new_version = self.dataset_repo.create_version_with_columns(
            db,
            dataset=dataset,
            version_number=next_ver_num,
            file_path=str(processed_path),
            file_format="csv",
            row_count=int(df_after.shape[0]),
            column_count=int(df_after.shape[1]),
            quality_score=float(profiled["quality_score"]),
            is_original=False,
            summary_note=summary_note,
            profile_json=profiled["profile_summary"],
            column_records=profiled["column_records"],
        )

        history = self.dataset_repo.record_cleaning_history(
            db,
            user_id=user.id,
            dataset_id=dataset.id,
            source_version_id=source_version.id,
            target_version_id=new_version.id,
            operations_json=[op.model_dump() for op in payload.operations],
            rows_before=int(df_before.shape[0]),
            rows_after=int(df_after.shape[0]),
            columns_before=int(df_before.shape[1]),
            columns_after=int(df_after.shape[1]),
            changes_summary_json=make_json_safe(
                {
                    "quality_score_before": source_version.quality_score,
                    "quality_score_after": new_version.quality_score,
                    "operation_reports": op_reports,
                }
            ),
        )

        return CleaningApplyResponse(
            dataset_id=dataset.id,
            source_version_id=source_version.id,
            new_version_id=new_version.id,
            new_version_number=new_version.version_number,
            rows_before=int(df_before.shape[0]),
            rows_after=int(df_after.shape[0]),
            columns_before=int(df_before.shape[1]),
            columns_after=int(df_after.shape[1]),
            quality_score_before=source_version.quality_score,
            quality_score_after=new_version.quality_score,
            operation_reports=make_json_safe(op_reports),
            cleaning_history_id=history.id,
            created_at=history.created_at,
        )

    def get_history(self, db: Session, user: User, dataset_id: int) -> list[CleaningHistoryItem]:
        self.dataset_repo.get_owned_dataset(db, dataset_id, user.id)
        records = self.dataset_repo.list_cleaning_history(db, dataset_id)
        return [CleaningHistoryItem.model_validate(r) for r in records]

    def _execute_pipeline(
        self, df: pd.DataFrame, operations: list[CleaningOperation]
    ) -> tuple[pd.DataFrame, list[dict[str, Any]]]:
        working = df.copy()
        reports: list[dict[str, Any]] = []

        for step in operations:
            report = self._apply_operation(working, step)
            working = report.pop("_df")
            reports.append(report)

        return working, reports

    def _validate_target_columns(
        self, df: pd.DataFrame, requested: list[str] | None, fallback_cols: list[str]
    ) -> list[str]:
        if requested is None:
            return fallback_cols
        missing = [c for c in requested if c not in df.columns]
        if missing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unknown column(s) specified in cleaning operation: {missing}.",
            )
        return requested

    def _apply_operation(self, df: pd.DataFrame, step: CleaningOperation) -> dict[str, Any]:
        op = step.op
        params = step.params or {}
        rows_start = len(df)
        cols_start = len(df.columns)

        if op == "remove_duplicates":
            subset = self._validate_target_columns(df, step.columns, list(df.columns)) if step.columns else None
            keep = params.get("keep", "first")
            if keep not in ("first", "last", False):
                keep = "first"
            df = df.drop_duplicates(subset=subset, keep=keep).reset_index(drop=True)
            removed = rows_start - len(df)
            return {
                "_df": df,
                "op": op,
                "rows_removed": removed,
                "details": f"Removed {removed} duplicate row(s).",
            }

        if op in ("impute_mean", "impute_median"):
            numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
            targets = self._validate_target_columns(df, step.columns, numeric_cols)
            imputed_counts: dict[str, int] = {}
            for col in targets:
                if not pd.api.types.is_numeric_dtype(df[col]):
                    coerced = pd.to_numeric(df[col], errors="coerce")
                    if coerced.notna().sum() == 0:
                        raise HTTPException(
                            status_code=status.HTTP_400_BAD_REQUEST,
                            detail=f"Column '{col}' is not numerical and cannot use {op}.",
                        )
                    df[col] = coerced
                na_count = int(df[col].isna().sum())
                if na_count > 0:
                    fill_val = df[col].mean() if op == "impute_mean" else df[col].median()
                    if pd.notna(fill_val):
                        df[col] = df[col].fillna(fill_val)
                        imputed_counts[col] = na_count
            return {
                "_df": df,
                "op": op,
                "imputed_cells": imputed_counts,
                "details": f"Imputed missing values across {len(imputed_counts)} column(s).",
            }

        if op == "impute_mode":
            targets = self._validate_target_columns(df, step.columns, list(df.columns))
            imputed_counts = {}
            for col in targets:
                na_count = int(df[col].isna().sum())
                if na_count > 0:
                    modes = df[col].dropna().mode()
                    if not modes.empty:
                        df[col] = df[col].fillna(modes.iloc[0])
                        imputed_counts[col] = na_count
            return {
                "_df": df,
                "op": op,
                "imputed_cells": imputed_counts,
                "details": f"Mode-imputed {len(imputed_counts)} column(s).",
            }

        if op == "fill_forward":
            targets = self._validate_target_columns(df, step.columns, list(df.columns))
            before_na = int(df[targets].isna().sum().sum())
            df[targets] = df[targets].ffill()
            after_na = int(df[targets].isna().sum().sum())
            return {
                "_df": df,
                "op": op,
                "cells_filled": before_na - after_na,
                "details": f"Forward-filled {before_na - after_na} missing cell(s).",
            }

        if op == "fill_backward":
            targets = self._validate_target_columns(df, step.columns, list(df.columns))
            before_na = int(df[targets].isna().sum().sum())
            df[targets] = df[targets].bfill()
            after_na = int(df[targets].isna().sum().sum())
            return {
                "_df": df,
                "op": op,
                "cells_filled": before_na - after_na,
                "details": f"Backward-filled {before_na - after_na} missing cell(s).",
            }

        if op == "drop_missing_rows":
            targets = self._validate_target_columns(df, step.columns, list(df.columns))
            how = params.get("how", "any")
            if how not in ("any", "all"):
                how = "any"
            df = df.dropna(subset=targets, how=how).reset_index(drop=True)
            removed = rows_start - len(df)
            return {
                "_df": df,
                "op": op,
                "rows_removed": removed,
                "details": f"Dropped {removed} row(s) containing missing values.",
            }

        if op == "correct_dtypes":
            type_map: dict[str, str] = params.get("column_types") or {}
            if not type_map:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="correct_dtypes requires params.column_types mapping.",
                )
            converted: dict[str, str] = {}
            for col, target_type in type_map.items():
                if col not in df.columns:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Unknown column '{col}' in correct_dtypes.",
                    )
                t_lower = target_type.lower().strip()
                if t_lower in ("int", "integer"):
                    df[col] = pd.to_numeric(df[col], errors="coerce").round().astype("Int64")
                elif t_lower in ("float", "numerical", "numeric"):
                    df[col] = pd.to_numeric(df[col], errors="coerce")
                elif t_lower in ("datetime", "date"):
                    with warnings.catch_warnings():
                        warnings.simplefilter("ignore", UserWarning)
                        df[col] = pd.to_datetime(df[col], errors="coerce")
                elif t_lower in ("bool", "boolean"):
                    df[col] = df[col].map(
                        lambda x: True
                        if str(x).strip().lower() in {"true", "yes", "y", "1", "t"}
                        else (
                            False
                            if str(x).strip().lower() in {"false", "no", "n", "0", "f"}
                            else np.nan
                        )
                    )
                elif t_lower in ("str", "string", "categorical"):
                    df[col] = df[col].astype("string")
                else:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Unsupported target dtype '{target_type}'.",
                    )
                converted[col] = t_lower
            return {
                "_df": df,
                "op": op,
                "converted_columns": converted,
                "details": f"Converted dtypes for {len(converted)} column(s).",
            }

        if op == "normalize_dates":
            targets = self._validate_target_columns(df, step.columns, [])
            if not targets:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="normalize_dates requires target columns.",
                )
            date_format = params.get("date_format", "%Y-%m-%d")
            normalized_cols: list[str] = []
            for col in targets:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore", UserWarning)
                    parsed = pd.to_datetime(df[col], errors="coerce")
                df[col] = parsed.dt.strftime(date_format)
                normalized_cols.append(col)
            return {
                "_df": df,
                "op": op,
                "normalized_columns": normalized_cols,
                "details": f"Normalized date formatting ({date_format}) on {len(normalized_cols)} column(s).",
            }

        if op == "trim_whitespace":
            obj_cols = df.select_dtypes(include=["object", "string"]).columns.tolist()
            targets = self._validate_target_columns(df, step.columns, obj_cols)
            replace_placeholders = bool(params.get("replace_placeholders", True))
            placeholders_replaced = 0
            for col in targets:
                if pd.api.types.is_object_dtype(df[col]) or pd.api.types.is_string_dtype(df[col]):
                    mask_not_na = df[col].notna()
                    cleaned = df.loc[mask_not_na, col].astype(str).str.strip()
                    df.loc[mask_not_na, col] = cleaned
                    if replace_placeholders:
                        ph_mask = mask_not_na & df[col].astype(str).str.lower().isin(PLACEHOLDER_MISSING_TOKENS)
                        placeholders_replaced += int(ph_mask.sum())
                        df.loc[ph_mask, col] = np.nan
            return {
                "_df": df,
                "op": op,
                "columns_processed": targets,
                "placeholders_converted_to_null": placeholders_replaced,
                "details": f"Trimmed whitespace on {len(targets)} column(s); replaced {placeholders_replaced} placeholder token(s).",
            }

        if op == "normalize_categorical":
            obj_cols = df.select_dtypes(include=["object", "string", "category"]).columns.tolist()
            targets = self._validate_target_columns(df, step.columns, obj_cols)
            case = str(params.get("case", "title")).lower()
            strip_ws = bool(params.get("strip_whitespace", True))
            for col in targets:
                mask = df[col].notna()
                s = df.loc[mask, col].astype(str)
                if strip_ws:
                    s = s.str.strip()
                if case == "lower":
                    s = s.str.lower()
                elif case == "upper":
                    s = s.str.upper()
                else:
                    s = s.str.title()
                df.loc[mask, col] = s
            return {
                "_df": df,
                "op": op,
                "columns_processed": targets,
                "case": case,
                "details": f"Normalized categorical values ({case}) in {len(targets)} column(s).",
            }

        if op == "scale_numerical":
            numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
            targets = self._validate_target_columns(df, step.columns, numeric_cols)
            method = str(params.get("method", "standard")).lower()
            scaler_map = {
                "standard": StandardScaler(),
                "minmax": MinMaxScaler(),
                "robust": RobustScaler(),
            }
            if method not in scaler_map:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Unsupported scaling method. Choose standard, minmax, or robust.",
                )
            scaler = scaler_map[method]
            for col in targets:
                valid_mask = df[col].notna()
                if valid_mask.sum() > 0:
                    values = df.loc[valid_mask, [col]].astype(float)
                    df.loc[valid_mask, col] = scaler.fit_transform(values).ravel()
            return {
                "_df": df,
                "op": op,
                "columns_scaled": targets,
                "method": method,
                "details": f"Applied {method} scaling to {len(targets)} column(s).",
            }

        if op == "encode_categorical":
            obj_cols = df.select_dtypes(include=["object", "string", "category"]).columns.tolist()
            targets = self._validate_target_columns(df, step.columns, obj_cols)
            method = str(params.get("method", "onehot")).lower()
            if method == "label":
                for col in targets:
                    le = LabelEncoder()
                    non_null_mask = df[col].notna()
                    if non_null_mask.sum() > 0:
                        encoded = le.fit_transform(df.loc[non_null_mask, col].astype(str))
                        df.loc[non_null_mask, col] = encoded
                        df[col] = pd.to_numeric(df[col], errors="coerce")
            elif method == "onehot":
                drop_first = bool(params.get("drop_first", False))
                df = pd.get_dummies(df, columns=targets, drop_first=drop_first, dtype=int)
            else:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Unsupported encoding method. Choose onehot or label.",
                )
            return {
                "_df": df,
                "op": op,
                "columns_encoded": targets,
                "method": method,
                "columns_after": len(df.columns),
                "details": f"Applied {method} encoding to {len(targets)} column(s).",
            }

        if op == "treat_outliers":
            numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
            targets = self._validate_target_columns(df, step.columns, numeric_cols)
            method = str(params.get("method", "iqr")).lower()
            action = str(params.get("action", "clip")).lower()
            threshold = float(params.get("threshold", 1.5 if method == "iqr" else 3.0))
            affected_counts: dict[str, int] = {}
            rows_to_keep = pd.Series(True, index=df.index)

            for col in targets:
                series = pd.to_numeric(df[col], errors="coerce")
                valid = series.dropna()
                if valid.empty:
                    continue
                if method == "zscore":
                    std = float(valid.std(ddof=1))
                    if std == 0:
                        continue
                    mean = float(valid.mean())
                    lower = mean - threshold * std
                    upper = mean + threshold * std
                else:
                    q25 = float(valid.quantile(0.25))
                    q75 = float(valid.quantile(0.75))
                    iqr = q75 - q25
                    if iqr == 0:
                        continue
                    lower = q25 - threshold * iqr
                    upper = q75 + threshold * iqr

                outlier_mask = (series < lower) | (series > upper)
                count = int(outlier_mask.sum())
                if count > 0:
                    affected_counts[col] = count
                    if action == "remove":
                        rows_to_keep &= ~outlier_mask.fillna(False)
                    else:
                        df[col] = series.clip(lower=lower, upper=upper)

            if action == "remove":
                df = df.loc[rows_to_keep].reset_index(drop=True)

            return {
                "_df": df,
                "op": op,
                "method": method,
                "action": action,
                "outliers_treated_per_column": affected_counts,
                "rows_removed": rows_start - len(df),
                "details": f"Treated outliers using {method} ({action}) across {len(affected_counts)} column(s).",
            }

        if op == "drop_columns":
            targets = self._validate_target_columns(df, step.columns, [])
            if not targets:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="drop_columns requires at least one column name.",
                )
            df = df.drop(columns=targets)
            return {
                "_df": df,
                "op": op,
                "dropped_columns": targets,
                "columns_removed": cols_start - len(df.columns),
                "details": f"Dropped column(s): {', '.join(targets)}.",
            }

        if op == "rename_columns":
            mapping: dict[str, str] = params.get("mapping") or {}
            if not mapping:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="rename_columns requires params.mapping dict.",
                )
            missing = [src for src in mapping if src not in df.columns]
            if missing:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Cannot rename unknown column(s): {missing}.",
                )
            df = df.rename(columns=mapping)
            return {
                "_df": df,
                "op": op,
                "mapping": mapping,
                "details": f"Renamed {len(mapping)} column(s).",
            }

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported cleaning operation '{op}'.",
        )
