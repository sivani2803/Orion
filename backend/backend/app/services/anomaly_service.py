"""Automated anomaly detection service (IQR, Z-score, Isolation Forest)."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

from app.utils.dataframe_utils import infer_column_semantic_type, is_identifier_candidate, make_json_safe


class AnomalyService:
    """Identifies univariate and multivariate unusual observations safely."""

    def detect(self, df: pd.DataFrame, *, max_examples: int = 15) -> dict[str, Any]:
        numerical_cols: list[str] = []
        for col in df.columns:
            sem = infer_column_semantic_type(df[col], col)
            if sem == "numerical" and not is_identifier_candidate(df[col], col, sem):
                numerical_cols.append(col)

        limitations: list[str] = [
            "Statistical anomalies highlight unusual values relative to the sample distribution "
            "and may represent genuine rare events rather than data errors."
        ]

        if not numerical_cols:
            return make_json_safe(
                {
                    "total_rows_analyzed": int(len(df)),
                    "methods_applied": [],
                    "univariate_anomalies": {},
                    "multivariate_anomalies": {"applied": False, "reason": "No non-identifier numerical columns."},
                    "consensus_anomaly_rows": [],
                    "summary": "Anomaly detection skipped because no analytical numerical columns were found.",
                    "limitations": limitations,
                }
            )

        methods_applied = ["iqr", "zscore"]
        univariate: dict[str, Any] = {}
        row_flags: dict[int, set[str]] = {}

        for col in numerical_cols:
            series = pd.to_numeric(df[col], errors="coerce")
            valid = series.dropna()
            valid = valid[np.isfinite(valid)]
            if len(valid) < 5:
                continue

            q25 = float(valid.quantile(0.25))
            q75 = float(valid.quantile(0.75))
            iqr = q75 - q25
            mean = float(valid.mean())
            std = float(valid.std(ddof=1))

            iqr_indices: list[int] = []
            lower_fence = None
            upper_fence = None
            if iqr > 0:
                lower_fence = q25 - 1.5 * iqr
                upper_fence = q75 + 1.5 * iqr
                iqr_mask = (series < lower_fence) | (series > upper_fence)
                iqr_indices = [int(i) for i in df.index[iqr_mask.fillna(False)].tolist()]
                for idx in iqr_indices:
                    row_flags.setdefault(idx, set()).add(f"iqr:{col}")

            z_indices: list[int] = []
            if std > 0:
                z_scores = (series - mean) / std
                z_mask = z_scores.abs() >= 3.0
                z_indices = [int(i) for i in df.index[z_mask.fillna(False)].tolist()]
                for idx in z_indices:
                    row_flags.setdefault(idx, set()).add(f"zscore:{col}")

            combined = sorted(set(iqr_indices) | set(z_indices))
            if combined:
                examples = [
                    {
                        "row_index": idx,
                        "value": round(float(series.loc[idx]), 4),
                        "flagged_by": [
                            m for m, idxs in (("iqr", iqr_indices), ("zscore", z_indices)) if idx in idxs
                        ],
                    }
                    for idx in combined[:max_examples]
                ]
                univariate[col] = {
                    "iqr_anomaly_count": len(iqr_indices),
                    "zscore_anomaly_count": len(z_indices),
                    "total_unique_anomalies": len(combined),
                    "iqr_bounds": (
                        {"lower": round(lower_fence, 4), "upper": round(upper_fence, 4)}
                        if lower_fence is not None
                        else None
                    ),
                    "examples": examples,
                }

        # Multivariate Isolation Forest
        multivariate: dict[str, Any] = {"applied": False}
        valid_num_cols = [
            c for c in numerical_cols
            if pd.to_numeric(df[c], errors="coerce").dropna().std(ddof=1) > 0
        ]
        if len(valid_num_cols) >= 2:
            sub = df[valid_num_cols].apply(pd.to_numeric, errors="coerce")
            sub = sub.replace([np.inf, -np.inf], np.nan)
            complete_mask = sub.notna().all(axis=1)
            complete_df = sub.loc[complete_mask]

            if len(complete_df) >= 20:
                methods_applied.append("isolation_forest")
                scaler = StandardScaler()
                scaled = scaler.fit_transform(complete_df.to_numpy(dtype=float))
                iso = IsolationForest(
                    n_estimators=100,
                    contamination="auto",
                    random_state=42,
                )
                preds = iso.fit_predict(scaled)
                scores = iso.decision_function(scaled)
                anomaly_positions = np.where(preds == -1)[0]
                iso_indices = [int(complete_df.index[pos]) for pos in anomaly_positions]
                for idx in iso_indices:
                    row_flags.setdefault(idx, set()).add("isolation_forest")

                # Sort most anomalous (lowest decision score first)
                ranked_positions = sorted(anomaly_positions, key=lambda p: float(scores[p]))
                iso_examples = []
                for pos in ranked_positions[:max_examples]:
                    row_idx = int(complete_df.index[pos])
                    iso_examples.append(
                        {
                            "row_index": row_idx,
                            "anomaly_score": round(float(-scores[pos]), 4),
                            "values": {
                                c: round(float(complete_df.loc[row_idx, c]), 4)
                                for c in valid_num_cols[:6]
                            },
                        }
                    )

                multivariate = {
                    "applied": True,
                    "features_used": valid_num_cols,
                    "rows_evaluated": int(len(complete_df)),
                    "anomaly_count": len(iso_indices),
                    "anomaly_percentage": round((len(iso_indices) / len(complete_df)) * 100.0, 2),
                    "examples": iso_examples,
                }
            else:
                multivariate = {
                    "applied": False,
                    "reason": "Fewer than 20 complete numerical rows available for Isolation Forest.",
                }
        else:
            multivariate = {
                "applied": False,
                "reason": "At least 2 non-constant numerical columns are required for Isolation Forest.",
            }

        consensus_rows = []
        for idx, reasons in sorted(row_flags.items(), key=lambda kv: len(kv[1]), reverse=True):
            if len(reasons) >= 2:
                row_preview = df.loc[idx].head(6).to_dict()
                consensus_rows.append(
                    {
                        "row_index": idx,
                        "signal_count": len(reasons),
                        "signals": sorted(reasons),
                        "row_preview": row_preview,
                    }
                )

        summary = (
            f"Evaluated {len(df)} rows across {len(numerical_cols)} numerical column(s) using "
            f"{', '.join(methods_applied)}. Found univariate anomalies in {len(univariate)} column(s) "
            f"and {len(consensus_rows)} multi-signal consensus anomalous row(s)."
        )

        return make_json_safe(
            {
                "total_rows_analyzed": int(len(df)),
                "methods_applied": methods_applied,
                "univariate_anomalies": univariate,
                "multivariate_anomalies": multivariate,
                "consensus_anomaly_rows": consensus_rows[:max_examples],
                "summary": summary,
                "limitations": limitations,
            }
        )
