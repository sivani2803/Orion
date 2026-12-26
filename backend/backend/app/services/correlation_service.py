"""Correlation analysis service (Pearson and Spearman with safe handling)."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from scipy import stats

from app.utils.dataframe_utils import infer_column_semantic_type, is_identifier_candidate, make_json_safe


class CorrelationService:
    """Computes Pearson and Spearman correlations while preventing causal misinterpretation."""

    CAUSATION_DISCLAIMER = (
        "Correlation measures statistical association, not causation. "
        "Confounding variables, shared trends, or reverse causality may explain observed relationships."
    )

    def analyze(self, df: pd.DataFrame, *, include_identifiers: bool = False) -> dict[str, Any]:
        candidate_cols: list[str] = []
        excluded_constant: list[str] = []

        numeric_df = pd.DataFrame(index=df.index)
        for col in df.columns:
            sem = infer_column_semantic_type(df[col], col)
            if sem != "numerical":
                continue
            if not include_identifiers and is_identifier_candidate(df[col], col, sem):
                continue
            series = pd.to_numeric(df[col], errors="coerce")
            valid = series.dropna()
            valid = valid[np.isfinite(valid)]
            if len(valid) < 3 or float(valid.std(ddof=1)) == 0.0:
                excluded_constant.append(col)
                continue
            numeric_df[col] = series
            candidate_cols.append(col)

        if len(candidate_cols) < 2:
            return make_json_safe(
                {
                    "columns": candidate_cols,
                    "excluded_constant_columns": excluded_constant,
                    "pearson_matrix": {},
                    "spearman_matrix": {},
                    "top_relationships": [],
                    "causation_disclaimer": self.CAUSATION_DISCLAIMER,
                }
            )

        pearson_corr = numeric_df.corr(method="pearson")
        spearman_corr = numeric_df.corr(method="spearman")

        pearson_matrix = {
            c1: {
                c2: (round(float(pearson_corr.loc[c1, c2]), 4) if pd.notna(pearson_corr.loc[c1, c2]) else None)
                for c2 in candidate_cols
            }
            for c1 in candidate_cols
        }
        spearman_matrix = {
            c1: {
                c2: (round(float(spearman_corr.loc[c1, c2]), 4) if pd.notna(spearman_corr.loc[c1, c2]) else None)
                for c2 in candidate_cols
            }
            for c1 in candidate_cols
        }

        pairs: list[dict[str, Any]] = []
        for i in range(len(candidate_cols)):
            for j in range(i + 1, len(candidate_cols)):
                c1, c2 = candidate_cols[i], candidate_cols[j]
                sub = numeric_df[[c1, c2]].dropna()
                if len(sub) < 3:
                    continue
                if sub[c1].std(ddof=1) == 0 or sub[c2].std(ddof=1) == 0:
                    continue

                p_r, p_pval = stats.pearsonr(sub[c1], sub[c2])
                s_rho, s_pval = stats.spearmanr(sub[c1], sub[c2])
                abs_r = abs(float(p_r)) if np.isfinite(p_r) else 0.0
                if abs_r >= 0.7:
                    strength = "strong"
                elif abs_r >= 0.4:
                    strength = "moderate"
                elif abs_r >= 0.2:
                    strength = "weak"
                else:
                    strength = "negligible"
                direction = "positive" if p_r >= 0 else "negative"

                interp = (
                    f"'{c1}' and '{c2}' show a {strength} {direction} linear association "
                    f"(Pearson r={p_r:.3f}, p={p_pval:.4f}; Spearman rho={s_rho:.3f}). "
                    "This reflects statistical co-movement rather than proven cause and effect."
                )

                pairs.append(
                    {
                        "column_a": c1,
                        "column_b": c2,
                        "pearson_r": round(float(p_r), 4) if np.isfinite(p_r) else None,
                        "pearson_p_value": round(float(p_pval), 6) if np.isfinite(p_pval) else None,
                        "spearman_rho": round(float(s_rho), 4) if np.isfinite(s_rho) else None,
                        "spearman_p_value": round(float(s_pval), 6) if np.isfinite(s_pval) else None,
                        "strength": strength,
                        "direction": direction,
                        "interpretation": interp,
                    }
                )

        pairs.sort(key=lambda item: abs(item["pearson_r"] or 0.0), reverse=True)

        return make_json_safe(
            {
                "columns": candidate_cols,
                "excluded_constant_columns": excluded_constant,
                "pearson_matrix": pearson_matrix,
                "spearman_matrix": spearman_matrix,
                "top_relationships": pairs[:20],
                "causation_disclaimer": self.CAUSATION_DISCLAIMER,
            }
        )
