"""Automated descriptive and inferential statistical analysis service."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from scipy import stats

from app.utils.dataframe_utils import infer_column_semantic_type, is_identifier_candidate, make_json_safe


class StatisticsService:
    """Computes descriptive statistics, frequencies, grouped summaries, cross-tabs, and hypothesis tests."""

    def analyze(
        self,
        df: pd.DataFrame,
        *,
        group_by: str | None = None,
        metric: str | None = None,
    ) -> dict[str, Any]:
        """Run comprehensive statistical analysis on a DataFrame."""
        numerical_cols: list[str] = []
        categorical_cols: list[str] = []

        for col in df.columns:
            sem = infer_column_semantic_type(df[col], col)
            is_id = is_identifier_candidate(df[col], col, sem)
            if sem == "numerical" and not is_id:
                numerical_cols.append(col)
            elif sem in ("categorical", "boolean") and not is_id:
                categorical_cols.append(col)

        numerical_stats: dict[str, Any] = {}
        limitations: list[str] = []
        interpretations: list[str] = []

        for col in numerical_cols:
            col_stat = self._compute_numerical_stats(df[col])
            numerical_stats[col] = col_stat
            if col_stat.get("is_constant"):
                limitations.append(
                    f"Numerical column '{col}' is constant (std = 0); skewness, kurtosis, and variance tests are undefined."
                )
            elif col_stat.get("skewness") is not None and abs(col_stat["skewness"]) >= 1.0:
                direction = "right-skewed" if col_stat["skewness"] > 0 else "left-skewed"
                interpretations.append(
                    f"'{col}' is markedly {direction} (skewness = {col_stat['skewness']}); "
                    f"median ({col_stat['median']}) represents typical observations better than mean ({col_stat['mean']})."
                )

        categorical_freq: dict[str, Any] = {}
        for col in categorical_cols:
            categorical_freq[col] = self._compute_frequency_distribution(df[col])

        grouped_aggs = self._compute_grouped_aggregations(
            df, categorical_cols, numerical_cols, group_by=group_by, metric=metric
        )
        cross_tabs, chi2_tests = self._compute_cross_tabulations(df, categorical_cols)
        group_tests = self._compute_group_comparison_tests(
            df, categorical_cols, numerical_cols, group_by=group_by, metric=metric
        )
        normality_tests = self._compute_normality_tests(df, numerical_cols)

        all_tests = normality_tests + group_tests + chi2_tests
        for test in all_tests:
            if test.get("assumptions_met") and test.get("significant"):
                interpretations.append(test["interpretation"])

        if not numerical_cols:
            limitations.append("No non-identifier numerical columns detected for continuous statistical metrics.")
        if not categorical_cols:
            limitations.append("No non-identifier categorical columns detected for group comparison or cross-tabulation.")

        interpretations.append(
            "Statistical significance indicates observed sample patterns unlikely under the null hypothesis alone, "
            "but does not establish causal relationships."
        )

        return make_json_safe(
            {
                "numerical_statistics": numerical_stats,
                "categorical_frequencies": categorical_freq,
                "grouped_aggregations": grouped_aggs,
                "cross_tabulations": cross_tabs,
                "statistical_tests": all_tests,
                "interpretations": interpretations,
                "limitations": limitations,
            }
        )

    def _compute_numerical_stats(self, series: pd.Series) -> dict[str, Any]:
        clean = pd.to_numeric(series, errors="coerce").dropna()
        clean = clean[np.isfinite(clean)]
        n = int(len(clean))
        if n == 0:
            return {"count": 0, "is_constant": True}

        arr = clean.to_numpy(dtype=float)
        mean_val = float(np.mean(arr))
        median_val = float(np.median(arr))
        min_val = float(np.min(arr))
        max_val = float(np.max(arr))
        std_val = float(np.std(arr, ddof=1)) if n > 1 else 0.0
        var_val = float(np.var(arr, ddof=1)) if n > 1 else 0.0
        is_constant = bool(std_val == 0.0)

        percentiles = np.percentile(arr, [5, 10, 25, 50, 75, 90, 95])
        q1, q2, q3 = float(percentiles[2]), float(percentiles[3]), float(percentiles[4])
        iqr = q3 - q1

        modes = clean.mode()
        mode_val = float(modes.iloc[0]) if not modes.empty else None
        skew_val = float(stats.skew(arr, bias=False)) if n >= 3 and not is_constant else None
        kurt_val = float(stats.kurtosis(arr, bias=False)) if n >= 4 and not is_constant else None

        return {
            "count": n,
            "missing_count": int(series.isna().sum()),
            "mean": round(mean_val, 4),
            "median": round(median_val, 4),
            "mode": round(mode_val, 4) if mode_val is not None else None,
            "min": round(min_val, 4),
            "max": round(max_val, 4),
            "range": round(max_val - min_val, 4),
            "std": round(std_val, 4),
            "variance": round(var_val, 4),
            "is_constant": is_constant,
            "quartiles": {"q1": round(q1, 4), "q2": round(q2, 4), "q3": round(q3, 4)},
            "iqr": round(iqr, 4),
            "percentiles": {
                "p5": round(float(percentiles[0]), 4),
                "p10": round(float(percentiles[1]), 4),
                "p25": round(q1, 4),
                "p50": round(q2, 4),
                "p75": round(q3, 4),
                "p90": round(float(percentiles[5]), 4),
                "p95": round(float(percentiles[6]), 4),
            },
            "skewness": round(skew_val, 4) if skew_val is not None else None,
            "kurtosis": round(kurt_val, 4) if kurt_val is not None else None,
        }

    def _compute_frequency_distribution(self, series: pd.Series) -> dict[str, Any]:
        non_null = series.dropna().astype(str).str.strip()
        total = int(len(non_null))
        if total == 0:
            return {"count": 0, "unique": 0, "frequencies": []}

        vc = non_null.value_counts()
        frequencies = [
            {
                "value": str(label),
                "count": int(cnt),
                "percentage": round((int(cnt) / total) * 100.0, 2),
            }
            for label, cnt in vc.head(20).items()
        ]
        return {
            "count": total,
            "unique": int(non_null.nunique()),
            "mode": str(vc.index[0]),
            "frequencies": frequencies,
        }

    def _compute_grouped_aggregations(
        self,
        df: pd.DataFrame,
        categorical_cols: list[str],
        numerical_cols: list[str],
        *,
        group_by: str | None = None,
        metric: str | None = None,
    ) -> list[dict[str, Any]]:
        if not categorical_cols or not numerical_cols:
            return []

        selected_cats = [group_by] if group_by and group_by in df.columns else [
            c for c in categorical_cols if 2 <= df[c].nunique(dropna=True) <= 25
        ][:3]
        selected_nums = [metric] if metric and metric in df.columns else numerical_cols[:3]

        results: list[dict[str, Any]] = []
        for cat in selected_cats:
            for num in selected_nums:
                if cat == num:
                    continue
                subset = df[[cat, num]].copy()
                subset[num] = pd.to_numeric(subset[num], errors="coerce")
                subset = subset.dropna(subset=[cat, num])
                if subset.empty:
                    continue
                grouped = (
                    subset.groupby(cat, observed=True)[num]
                    .agg(["count", "sum", "mean", "median", "std", "min", "max"])
                    .sort_values(by="sum", ascending=False)
                    .head(15)
                )
                groups_list = []
                for idx, row in grouped.iterrows():
                    groups_list.append(
                        {
                            "category": str(idx),
                            "count": int(row["count"]),
                            "sum": round(float(row["sum"]), 4),
                            "mean": round(float(row["mean"]), 4),
                            "median": round(float(row["median"]), 4),
                            "std": round(float(row["std"]), 4) if pd.notna(row["std"]) else 0.0,
                            "min": round(float(row["min"]), 4),
                            "max": round(float(row["max"]), 4),
                        }
                    )
                results.append(
                    {
                        "group_by": cat,
                        "metric": num,
                        "groups": groups_list,
                    }
                )
        return results

    def _compute_cross_tabulations(
        self, df: pd.DataFrame, categorical_cols: list[str]
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        low_card_cats = [c for c in categorical_cols if 2 <= df[c].nunique(dropna=True) <= 10]
        if len(low_card_cats) < 2:
            return [], []

        cross_tabs: list[dict[str, Any]] = []
        chi2_tests: list[dict[str, Any]] = []
        pairs_checked = 0

        for i in range(len(low_card_cats)):
            for j in range(i + 1, len(low_card_cats)):
                if pairs_checked >= 3:
                    break
                col_a, col_b = low_card_cats[i], low_card_cats[j]
                sub = df[[col_a, col_b]].dropna()
                if len(sub) < 10:
                    continue
                ct = pd.crosstab(sub[col_a].astype(str), sub[col_b].astype(str))
                if ct.shape[0] < 2 or ct.shape[1] < 2:
                    continue
                pairs_checked += 1

                table_dict = {
                    str(row_k): {str(col_k): int(val) for col_k, val in row_vals.items()}
                    for row_k, row_vals in ct.to_dict(orient="index").items()
                }
                cross_tabs.append(
                    {
                        "row_variable": col_a,
                        "column_variable": col_b,
                        "sample_size": int(len(sub)),
                        "table": table_dict,
                    }
                )

                chi2_stat, p_val, dof, expected = stats.chi2_contingency(ct.to_numpy())
                expected_arr = np.asarray(expected)
                pct_ge_5 = float((expected_arr >= 5).mean())
                min_expected = float(expected_arr.min())
                assumptions_met = bool(len(sub) >= 20 and min_expected >= 1.0 and pct_ge_5 >= 0.8)
                significant = bool(assumptions_met and p_val < 0.05)

                if assumptions_met:
                    interp = (
                        f"Chi-square test between '{col_a}' and '{col_b}' yielded chi2={chi2_stat:.3f}, "
                        f"df={dof}, p={p_val:.4f}, indicating "
                        + (
                            "a statistically significant association between the two categorical variables."
                            if significant
                            else "no statistically significant association at alpha=0.05."
                        )
                    )
                else:
                    interp = (
                        f"Chi-square test between '{col_a}' and '{col_b}' did not satisfy expected cell "
                        f"frequency assumptions (min expected count={min_expected:.2f}, cells>=5: {pct_ge_5*100:.1f}%); "
                        "result is reported for exploratory context only."
                    )

                chi2_tests.append(
                    {
                        "test_name": "Chi-Square Test of Independence",
                        "columns": [col_a, col_b],
                        "statistic": round(float(chi2_stat), 4),
                        "p_value": round(float(p_val), 6),
                        "degrees_of_freedom": int(dof),
                        "assumptions_met": assumptions_met,
                        "significant": significant,
                        "interpretation": interp,
                    }
                )
        return cross_tabs, chi2_tests

    def _compute_normality_tests(
        self, df: pd.DataFrame, numerical_cols: list[str]
    ) -> list[dict[str, Any]]:
        tests: list[dict[str, Any]] = []
        for col in numerical_cols[:5]:
            vals = pd.to_numeric(df[col], errors="coerce").dropna()
            vals = vals[np.isfinite(vals)]
            n = len(vals)
            if n < 8 or float(vals.std(ddof=1)) == 0.0:
                continue
            arr = vals.to_numpy(dtype=float)
            if n <= 5000:
                stat, p_val = stats.shapiro(arr)
                test_name = "Shapiro-Wilk Normality Test"
            else:
                stat, p_val = stats.normaltest(arr)
                test_name = "D'Agostino-Pearson Normality Test"
            is_normal = bool(p_val >= 0.05)
            tests.append(
                {
                    "test_name": test_name,
                    "columns": [col],
                    "sample_size": int(n),
                    "statistic": round(float(stat), 4),
                    "p_value": round(float(p_val), 6),
                    "assumptions_met": True,
                    "significant": not is_normal,
                    "interpretation": (
                        f"'{col}' appears approximately normally distributed (p={p_val:.4f} >= 0.05)."
                        if is_normal
                        else f"'{col}' deviates significantly from a normal distribution (p={p_val:.4f} < 0.05); non-parametric tests are preferred."
                    ),
                }
            )
        return tests

    def _compute_group_comparison_tests(
        self,
        df: pd.DataFrame,
        categorical_cols: list[str],
        numerical_cols: list[str],
        *,
        group_by: str | None = None,
        metric: str | None = None,
    ) -> list[dict[str, Any]]:
        if not categorical_cols or not numerical_cols:
            return []

        cat_col = group_by if group_by and group_by in df.columns else None
        if cat_col is None:
            candidates = [c for c in categorical_cols if 2 <= df[c].nunique(dropna=True) <= 8]
            if not candidates:
                return []
            cat_col = candidates[0]

        num_targets = [metric] if metric and metric in df.columns else numerical_cols[:2]
        tests: list[dict[str, Any]] = []

        for num_col in num_targets:
            if num_col == cat_col:
                continue
            sub = df[[cat_col, num_col]].copy()
            sub[num_col] = pd.to_numeric(sub[num_col], errors="coerce")
            sub = sub.dropna(subset=[cat_col, num_col])
            if len(sub) < 6:
                continue

            groups = [
                g[num_col].to_numpy(dtype=float)
                for _, g in sub.groupby(cat_col, observed=True)
                if len(g) >= 3
            ]
            if len(groups) < 2:
                continue
            if all(np.std(g, ddof=1) == 0.0 for g in groups):
                continue

            if len(groups) == 2:
                g1, g2 = groups[0], groups[1]
                # Welch's t-test
                t_stat, t_p = stats.ttest_ind(g1, g2, equal_var=False)
                # Mann-Whitney U non-parametric
                u_stat, u_p = stats.mannwhitneyu(g1, g2, alternative="two-sided")
                assumptions_met = bool(len(g1) >= 15 and len(g2) >= 15)
                tests.append(
                    {
                        "test_name": "Welch's Two-Sample t-test & Mann-Whitney U",
                        "columns": [cat_col, num_col],
                        "statistic": round(float(t_stat), 4),
                        "p_value": round(float(t_p), 6),
                        "nonparametric_statistic": round(float(u_stat), 4),
                        "nonparametric_p_value": round(float(u_p), 6),
                        "assumptions_met": True,
                        "significant": bool(u_p < 0.05),
                        "interpretation": (
                            f"Comparing '{num_col}' across the two '{cat_col}' groups shows a "
                            + (
                                f"statistically significant difference (Mann-Whitney p={u_p:.4f}, Welch t p={t_p:.4f})."
                                if u_p < 0.05
                                else f"no statistically significant difference (Mann-Whitney p={u_p:.4f}, Welch t p={t_p:.4f})."
                            )
                            + ("" if assumptions_met else " (Small group sample size < 15; rely on Mann-Whitney U.)")
                        ),
                    }
                )
            else:
                try:
                    f_stat, f_p = stats.f_oneway(*groups)
                    kw_stat, kw_p = stats.kruskal(*groups)
                except Exception:
                    continue
                if np.isnan(kw_stat) or np.isnan(kw_p):
                    continue
                sig = bool(kw_p < 0.05)
                tests.append(
                    {
                        "test_name": "One-Way ANOVA & Kruskal-Wallis H Test",
                        "columns": [cat_col, num_col],
                        "statistic": round(float(f_stat), 4) if not np.isnan(f_stat) else None,
                        "p_value": round(float(f_p), 6) if not np.isnan(f_p) else None,
                        "nonparametric_statistic": round(float(kw_stat), 4),
                        "nonparametric_p_value": round(float(kw_p), 6),
                        "group_count": len(groups),
                        "assumptions_met": True,
                        "significant": sig,
                        "interpretation": (
                            f"Across {len(groups)} groups of '{cat_col}', '{num_col}' shows "
                            + (
                                f"statistically significant variation between groups (Kruskal-Wallis H={kw_stat:.3f}, p={kw_p:.4f})."
                                if sig
                                else f"no statistically significant difference between groups (Kruskal-Wallis p={kw_p:.4f})."
                            )
                        ),
                    }
                )
        return tests
