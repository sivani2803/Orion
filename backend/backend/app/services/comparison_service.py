"""Comparative analytics engine across datasets, time periods, categories, regions, and variables."""

from __future__ import annotations

import json
import warnings
from typing import Any

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from fastapi import HTTPException, status
from scipy import stats
from sqlalchemy.orm import Session

from app.models.user import User
from app.repositories.comparison_repository import ComparisonRepository
from app.schemas.comparison import ComparisonRequest, ComparisonResponse
from app.services.dataset_service import DatasetService
from app.services.groq_service import GroqService
from app.utils.dataframe_utils import infer_column_semantic_type, is_identifier_candidate, make_json_safe


class ComparisonService:
    """Performs validated comparative analytics with Plotly visualizations and grounded narratives."""

    def __init__(
        self,
        dataset_service: DatasetService | None = None,
        comp_repo: ComparisonRepository | None = None,
        groq_service: GroqService | None = None,
    ) -> None:
        self.dataset_service = dataset_service or DatasetService()
        self.comp_repo = comp_repo or ComparisonRepository()
        self.groq_service = groq_service or GroqService()

    def generate_comparison(
        self, db: Session, user: User, payload: ComparisonRequest
    ) -> ComparisonResponse:
        ds1, v1, df1 = self.dataset_service.load_version_dataframe(
            db, user, payload.primary_dataset_id, version_id=payload.primary_version_id
        )

        mode = payload.comparison_mode
        limitations: list[str] = []

        if mode == "datasets":
            if payload.secondary_dataset_id is None:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="secondary_dataset_id is required when comparison_mode is 'datasets'.",
                )
            ds2, v2, df2 = self.dataset_service.load_version_dataframe(
                db, user, payload.secondary_dataset_id, version_id=payload.secondary_version_id
            )
            result = self._compare_two_datasets(
                df1=df1, df2=df2, name1=ds1.name, name2=ds2.name, payload=payload
            )
        elif mode == "time_periods":
            result = self._compare_time_periods(df1, payload)
        elif mode in ("categories", "regions"):
            result = self._compare_categories_or_regions(df1, payload)
        elif mode == "variables":
            result = self._compare_variables(df1, payload)
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported comparison_mode '{mode}'.",
            )

        limitations.extend(result.get("limitations", []))
        narrative, used_ai = self._generate_narrative(mode=mode, result=result)

        saved = self.comp_repo.create_comparison(
            db,
            user_id=user.id,
            primary_dataset_id=ds1.id,
            secondary_dataset_id=payload.secondary_dataset_id,
            comparison_mode=mode,
            config_json=make_json_safe(payload.model_dump()),
            results_json=make_json_safe(
                {
                    "compatibility_checks": result["compatibility_checks"],
                    "metrics_comparison": result["metrics_comparison"],
                    "distribution_comparison": result["distribution_comparison"],
                    "rankings": result["rankings"],
                    "limitations": limitations,
                }
            ),
            charts_json=make_json_safe(result["charts"]),
            narrative=narrative,
        )

        return ComparisonResponse(
            id=saved.id,
            comparison_mode=mode,
            primary_dataset_id=ds1.id,
            secondary_dataset_id=payload.secondary_dataset_id,
            compatibility_checks=make_json_safe(result["compatibility_checks"]),
            metrics_comparison=make_json_safe(result["metrics_comparison"]),
            distribution_comparison=make_json_safe(result["distribution_comparison"]),
            rankings=make_json_safe(result["rankings"]),
            charts=make_json_safe(result["charts"]),
            narrative=narrative,
            used_ai=used_ai,
            limitations=limitations,
            created_at=saved.created_at,
        )

    def _compare_two_datasets(
        self,
        *,
        df1: pd.DataFrame,
        df2: pd.DataFrame,
        name1: str,
        name2: str,
        payload: ComparisonRequest,
    ) -> dict[str, Any]:
        shared_cols = [c for c in df1.columns if c in df2.columns]
        if not shared_cols:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Datasets share no common column names and cannot be directly compared.",
            )

        compatible_num: list[str] = []
        type_mismatches: list[str] = []
        for col in shared_cols:
            t1 = infer_column_semantic_type(df1[col], col)
            t2 = infer_column_semantic_type(df2[col], col)
            if t1 != t2:
                type_mismatches.append(f"'{col}' ({t1} vs {t2})")
            elif t1 == "numerical" and not is_identifier_candidate(df1[col], col, t1):
                compatible_num.append(col)

        if payload.metric_column:
            if payload.metric_column not in shared_cols:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Metric column '{payload.metric_column}' is not present in both datasets.",
                )
            if payload.metric_column not in compatible_num:
                compatible_num = [payload.metric_column]

        if not compatible_num:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No type-compatible shared numerical columns found for dataset comparison.",
            )

        metrics_comp: dict[str, Any] = {}
        dist_comp: dict[str, Any] = {}
        rankings: list[dict[str, Any]] = []
        limitations: list[str] = []
        if type_mismatches:
            limitations.append(f"Excluded columns with mismatched semantic types: {', '.join(type_mismatches)}.")

        for col in compatible_num[:6]:
            s1 = pd.to_numeric(df1[col], errors="coerce").dropna()
            s2 = pd.to_numeric(df2[col], errors="coerce").dropna()
            if s1.empty or s2.empty:
                continue
            sum1, sum2 = float(s1.sum()), float(s2.sum())
            mean1, mean2 = float(s1.mean()), float(s2.mean())
            med1, med2 = float(s1.median()), float(s2.median())
            abs_diff_sum = sum2 - sum1
            pct_diff_sum = self._safe_pct_change(sum1, sum2)
            abs_diff_mean = mean2 - mean1
            pct_diff_mean = self._safe_pct_change(mean1, mean2)

            metrics_comp[col] = {
                name1: {"count": int(len(s1)), "sum": round(sum1, 4), "mean": round(mean1, 4), "median": round(med1, 4)},
                name2: {"count": int(len(s2)), "sum": round(sum2, 4), "mean": round(mean2, 4), "median": round(med2, 4)},
                "sum_absolute_difference": round(abs_diff_sum, 4),
                "sum_percentage_change": pct_diff_sum,
                "mean_absolute_difference": round(abs_diff_mean, 4),
                "mean_percentage_change": pct_diff_mean,
            }

            ks_stat, ks_p = stats.ks_2samp(s1.to_numpy(dtype=float), s2.to_numpy(dtype=float))
            dist_comp[col] = {
                "ks_statistic": round(float(ks_stat), 4),
                "ks_p_value": round(float(ks_p), 6),
                "distribution_shift_significant": bool(ks_p < 0.05),
                f"{name1}_std": round(float(s1.std(ddof=1)), 4) if len(s1) > 1 else 0.0,
                f"{name2}_std": round(float(s2.std(ddof=1)), 4) if len(s2) > 1 else 0.0,
            }
            rankings.append(
                {
                    "metric": col,
                    "higher_mean_dataset": name2 if mean2 >= mean1 else name1,
                    "mean_percentage_change": pct_diff_mean,
                }
            )

        lead_col = compatible_num[0]
        fig = go.Figure(
            data=[
                go.Bar(
                    name=name1,
                    x=list(metrics_comp.keys()),
                    y=[metrics_comp[c][name1]["mean"] for c in metrics_comp],
                    marker_color="#312E81",
                ),
                go.Bar(
                    name=name2,
                    x=list(metrics_comp.keys()),
                    y=[metrics_comp[c][name2]["mean"] for c in metrics_comp],
                    marker_color="#0EA5E9",
                ),
            ]
        )
        fig.update_layout(
            barmode="group",
            title=f"Mean Metric Comparison: {name1} vs. {name2}",
            yaxis_title="Mean Value",
            template="plotly_white",
        )

        return {
            "compatibility_checks": {
                "compatible": True,
                "shared_columns_count": len(shared_cols),
                "compatible_numerical_columns": compatible_num,
                "type_mismatches": type_mismatches,
                "row_counts": {name1: int(len(df1)), name2: int(len(df2))},
            },
            "metrics_comparison": metrics_comp,
            "distribution_comparison": dist_comp,
            "rankings": rankings,
            "charts": [fig.to_plotly_json()],
            "limitations": limitations,
        }

    def _compare_time_periods(
        self, df: pd.DataFrame, payload: ComparisonRequest
    ) -> dict[str, Any]:
        date_col = payload.date_column or next(
            (c for c in df.columns if infer_column_semantic_type(df[c], c) == "datetime"), None
        )
        if not date_col or date_col not in df.columns:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Time-period comparison requires a valid datetime column.",
            )

        metric_col = payload.metric_column or next(
            (
                c for c in df.columns
                if infer_column_semantic_type(df[c], c) == "numerical"
                and not is_identifier_candidate(df[c], c, "numerical")
            ),
            None,
        )
        if not metric_col or metric_col not in df.columns:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Time-period comparison requires a valid numerical metric column.",
            )

        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            dt = pd.to_datetime(df[date_col], errors="coerce")

        work = df.copy()
        work["_metric"] = pd.to_numeric(work[metric_col], errors="coerce")
        if payload.period_granularity == "month":
            work["_period"] = dt.dt.strftime("%Y-%m")
        else:
            work["_period"] = dt.dt.year.astype("Int64").astype(str)

        work = work.dropna(subset=["_period", "_metric"])
        work = work[work["_period"] != "<NA>"]
        if work.empty:
            raise HTTPException(status_code=400, detail="No valid date/metric records found.")

        grouped = (
            work.groupby("_period")["_metric"]
            .agg(["count", "sum", "mean", "median", "std"])
            .sort_index()
        )
        periods_avail = list(grouped.index.astype(str))
        if len(periods_avail) < 2:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Need at least 2 distinct {payload.period_granularity}s to compare; found {periods_avail}.",
            )

        p_a = payload.period_a if payload.period_a in periods_avail else periods_avail[0]
        p_b = payload.period_b if payload.period_b in periods_avail else periods_avail[-1]

        row_a, row_b = grouped.loc[p_a], grouped.loc[p_b]
        abs_diff = float(row_b["sum"] - row_a["sum"])
        pct_chg = self._safe_pct_change(float(row_a["sum"]), float(row_b["sum"]))
        mean_pct_chg = self._safe_pct_change(float(row_a["mean"]), float(row_b["mean"]))

        rankings = [
            {
                "rank": idx + 1,
                "period": str(idx_p),
                "count": int(r["count"]),
                "sum": round(float(r["sum"]), 4),
                "mean": round(float(r["mean"]), 4),
                "median": round(float(r["median"]), 4),
            }
            for idx, (idx_p, r) in enumerate(
                grouped.sort_values("sum", ascending=False).iterrows()
            )
        ]

        # Period-over-period growth rates across all sorted periods
        period_series = []
        prev_sum = None
        for idx_p, r in grouped.iterrows():
            cur_sum = float(r["sum"])
            growth = self._safe_pct_change(prev_sum, cur_sum) if prev_sum is not None else None
            period_series.append(
                {"period": str(idx_p), "sum": round(cur_sum, 4), "growth_rate_pct": growth}
            )
            prev_sum = cur_sum

        fig = go.Figure(
            data=[
                go.Bar(
                    x=[p["period"] for p in period_series],
                    y=[p["sum"] for p in period_series],
                    marker_color="#4F46E5",
                    name=metric_col,
                )
            ]
        )
        fig.update_layout(
            title=f"{metric_col} Across {payload.period_granularity.title()}s",
            xaxis_title=date_col,
            yaxis_title=f"Sum of {metric_col}",
            template="plotly_white",
        )

        vals_a = work.loc[work["_period"] == p_a, "_metric"].to_numpy(dtype=float)
        vals_b = work.loc[work["_period"] == p_b, "_metric"].to_numpy(dtype=float)
        u_stat, u_p = stats.mannwhitneyu(vals_a, vals_b, alternative="two-sided") if len(vals_a) >= 2 and len(vals_b) >= 2 else (None, None)

        return {
            "compatibility_checks": {
                "compatible": True,
                "date_column": date_col,
                "metric_column": metric_col,
                "granularity": payload.period_granularity,
                "periods_compared": [p_a, p_b],
            },
            "metrics_comparison": {
                p_a: {"count": int(row_a["count"]), "sum": round(float(row_a["sum"]), 4), "mean": round(float(row_a["mean"]), 4)},
                p_b: {"count": int(row_b["count"]), "sum": round(float(row_b["sum"]), 4), "mean": round(float(row_b["mean"]), 4)},
                "sum_absolute_difference": round(abs_diff, 4),
                "sum_percentage_change": pct_chg,
                "mean_percentage_change": mean_pct_chg,
                "period_growth_series": period_series,
            },
            "distribution_comparison": {
                "mann_whitney_u": round(float(u_stat), 4) if u_stat is not None else None,
                "mann_whitney_p_value": round(float(u_p), 6) if u_p is not None else None,
            },
            "rankings": rankings,
            "charts": [fig.to_plotly_json()],
            "limitations": [
                "Percentage change is omitted when the baseline period value is zero."
            ] if pct_chg is None else [],
        }

    def _compare_categories_or_regions(
        self, df: pd.DataFrame, payload: ComparisonRequest
    ) -> dict[str, Any]:
        dim_col = payload.dimension_column or next(
            (
                c for c in df.columns
                if infer_column_semantic_type(df[c], c) in ("categorical", "boolean")
                and not is_identifier_candidate(df[c], c, "categorical")
            ),
            None,
        )
        metric_col = payload.metric_column or next(
            (
                c for c in df.columns
                if infer_column_semantic_type(df[c], c) == "numerical"
                and not is_identifier_candidate(df[c], c, "numerical")
            ),
            None,
        )
        if not dim_col or dim_col not in df.columns or not metric_col or metric_col not in df.columns:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Category/region comparison requires valid dimension_column and metric_column.",
            )

        work = df[[dim_col, metric_col]].copy()
        work[metric_col] = pd.to_numeric(work[metric_col], errors="coerce")
        work = work.dropna(subset=[dim_col, metric_col])
        work[dim_col] = work[dim_col].astype(str).str.strip()

        grouped = (
            work.groupby(dim_col)[metric_col]
            .agg(["count", "sum", "mean", "median", "std"])
            .sort_values("sum", ascending=False)
        )
        if len(grouped) < 2:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Need at least 2 categories in '{dim_col}' to compare.",
            )

        cats = list(grouped.index)
        g_a = payload.group_a if payload.group_a in cats else cats[0]
        g_b = payload.group_b if payload.group_b in cats else cats[-1]

        row_a, row_b = grouped.loc[g_a], grouped.loc[g_b]
        abs_diff = float(row_b["sum"] - row_a["sum"])
        pct_chg = self._safe_pct_change(float(row_a["sum"]), float(row_b["sum"]))

        rankings = [
            {
                "rank": idx + 1,
                "category": str(cat_name),
                "count": int(r["count"]),
                "sum": round(float(r["sum"]), 4),
                "mean": round(float(r["mean"]), 4),
                "median": round(float(r["median"]), 4),
            }
            for idx, (cat_name, r) in enumerate(grouped.head(20).iterrows())
        ]

        fig = go.Figure(
            data=[
                go.Bar(
                    x=[r["category"] for r in rankings],
                    y=[r["sum"] for r in rankings],
                    marker_color="#4F46E5",
                    name=f"Total {metric_col}",
                )
            ]
        )
        fig.update_layout(
            title=f"{metric_col} Comparison Across {dim_col}",
            xaxis_title=dim_col,
            yaxis_title=f"Sum of {metric_col}",
            template="plotly_white",
        )

        vals_a = work.loc[work[dim_col] == g_a, metric_col].to_numpy(dtype=float)
        vals_b = work.loc[work[dim_col] == g_b, metric_col].to_numpy(dtype=float)
        u_stat, u_p = stats.mannwhitneyu(vals_a, vals_b, alternative="two-sided") if len(vals_a) >= 2 and len(vals_b) >= 2 else (None, None)

        return {
            "compatibility_checks": {
                "compatible": True,
                "dimension_column": dim_col,
                "metric_column": metric_col,
                "categories_compared": [g_a, g_b],
                "total_categories": len(cats),
            },
            "metrics_comparison": {
                g_a: {"count": int(row_a["count"]), "sum": round(float(row_a["sum"]), 4), "mean": round(float(row_a["mean"]), 4)},
                g_b: {"count": int(row_b["count"]), "sum": round(float(row_b["sum"]), 4), "mean": round(float(row_b["mean"]), 4)},
                "sum_absolute_difference": round(abs_diff, 4),
                "sum_percentage_change": pct_chg,
                "mean_absolute_difference": round(float(row_b["mean"] - row_a["mean"]), 4),
                "mean_percentage_change": self._safe_pct_change(float(row_a["mean"]), float(row_b["mean"])),
            },
            "distribution_comparison": {
                "mann_whitney_u": round(float(u_stat), 4) if u_stat is not None else None,
                "mann_whitney_p_value": round(float(u_p), 6) if u_p is not None else None,
            },
            "rankings": rankings,
            "charts": [fig.to_plotly_json()],
            "limitations": [],
        }

    def _compare_variables(self, df: pd.DataFrame, payload: ComparisonRequest) -> dict[str, Any]:
        vars_list = list(payload.variables)
        if not vars_list:
            if payload.metric_column and payload.secondary_metric_column:
                vars_list = [payload.metric_column, payload.secondary_metric_column]
            else:
                vars_list = [
                    c for c in df.columns
                    if infer_column_semantic_type(df[c], c) == "numerical"
                    and not is_identifier_candidate(df[c], c, "numerical")
                ][:5]

        if len(vars_list) < 2:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Variable comparison requires at least 2 numerical columns.",
            )

        for v in vars_list:
            if v not in df.columns:
                raise HTTPException(status_code=400, detail=f"Unknown variable '{v}'.")
            if infer_column_semantic_type(df[v], v) != "numerical":
                coerced = pd.to_numeric(df[v], errors="coerce")
                if coerced.notna().sum() == 0:
                    raise HTTPException(
                        status_code=400,
                        detail=f"Variable '{v}' is non-numerical and cannot be compared numerically.",
                    )

        metrics_comp: dict[str, Any] = {}
        rankings: list[dict[str, Any]] = []
        fig = go.Figure()

        for v in vars_list:
            s = pd.to_numeric(df[v], errors="coerce").dropna()
            if s.empty:
                continue
            mean_v, med_v, std_v = float(s.mean()), float(s.median()), (float(s.std(ddof=1)) if len(s) > 1 else 0.0)
            metrics_comp[v] = {
                "count": int(len(s)),
                "sum": round(float(s.sum()), 4),
                "mean": round(mean_v, 4),
                "median": round(med_v, 4),
                "std": round(std_v, 4),
                "min": round(float(s.min()), 4),
                "max": round(float(s.max()), 4),
                "cv": round(std_v / abs(mean_v), 4) if abs(mean_v) > 1e-9 else None,
            }
            rankings.append({"variable": v, "mean": round(mean_v, 4), "median": round(med_v, 4)})
            fig.add_trace(go.Box(y=s.head(500).tolist(), name=v))

        rankings.sort(key=lambda r: r["mean"], reverse=True)
        fig.update_layout(
            title="Variable Distribution Comparison",
            yaxis_title="Value",
            template="plotly_white",
        )

        # Pairwise comparison between first two variables
        v1, v2 = vars_list[0], vars_list[1]
        pair_df = df[[v1, v2]].apply(pd.to_numeric, errors="coerce").dropna()
        pair_corr = (
            float(pair_df[v1].corr(pair_df[v2]))
            if len(pair_df) >= 3 and pair_df[v1].std() > 0 and pair_df[v2].std() > 0
            else None
        )
        mean1 = metrics_comp[v1]["mean"]
        mean2 = metrics_comp[v2]["mean"]

        return {
            "compatibility_checks": {
                "compatible": True,
                "variables_compared": vars_list,
                "unit_warning": "Verify variables share comparable units before interpreting absolute differences.",
            },
            "metrics_comparison": {
                "per_variable": metrics_comp,
                "primary_pair_difference": {
                    "variable_a": v1,
                    "variable_b": v2,
                    "mean_difference_b_minus_a": round(mean2 - mean1, 4),
                    "mean_percentage_difference": self._safe_pct_change(mean1, mean2),
                    "pearson_r": round(pair_corr, 4) if pair_corr is not None else None,
                },
            },
            "distribution_comparison": {"box_comparison_variables": vars_list},
            "rankings": rankings,
            "charts": [fig.to_plotly_json()],
            "limitations": [
                "Comparing variables with different scales or units (e.g., currency vs. percentage) should rely on standardized dispersion (CV) or correlation rather than raw difference."
            ],
        }

    def _generate_narrative(self, *, mode: str, result: dict[str, Any]) -> tuple[str, bool]:
        if self.groq_service.is_configured:
            sys_prompt = (
                "You are ORION's comparative intelligence analyst. Summarize the provided comparative metrics "
                "accurately in 2-4 crisp sentences. Cite only numbers present in the input JSON."
            )
            text, _model = self.groq_service.generate_text(
                system_prompt=sys_prompt,
                user_prompt=json.dumps(
                    {
                        "comparison_mode": mode,
                        "metrics_comparison": result["metrics_comparison"],
                        "rankings": result["rankings"][:5],
                    },
                    default=str,
                ),
                temperature=0.2,
                max_tokens=400,
            )
            if text:
                return text, False

        # Deterministic comparative summary
        mc = result.get("metrics_comparison", {})
        ranks = result.get("rankings", [])
        if mode in ("time_periods", "categories", "regions") and "sum_absolute_difference" in mc:
            pct = mc.get("sum_percentage_change")
            pct_str = f" ({pct:+.2f}%)" if pct is not None else " (baseline was 0)"
            top_item = ranks[0] if ranks else {}
            label = top_item.get("period") or top_item.get("category") or "Top segment"
            return (
                f"Comparison across {mode.replace('_', ' ')} shows an absolute difference of "
                f"{mc['sum_absolute_difference']}{pct_str}. Top ranked item is '{label}' "
                f"with total {top_item.get('sum', 'N/A')} and mean {top_item.get('mean', 'N/A')}."
            )
        if mode == "datasets" and mc:
            first_metric = next(iter(mc.keys()))
            m = mc[first_metric]
            return (
                f"Dataset comparison evaluated {len(mc)} shared numerical metric(s). For '{first_metric}', "
                f"total changed by {m['sum_absolute_difference']} ({m['sum_percentage_change']}%), "
                f"and mean shifted by {m['mean_absolute_difference']}."
            )
        if mode == "variables" and "primary_pair_difference" in mc:
            pp = mc["primary_pair_difference"]
            return (
                f"Comparing variables {', '.join(ranks[i]['variable'] for i in range(min(3, len(ranks))))}: "
                f"between '{pp['variable_a']}' and '{pp['variable_b']}', mean difference is "
                f"{pp['mean_difference_b_minus_a']} (Pearson r={pp['pearson_r']})."
            )
        return "Comparative analysis completed."

    @staticmethod
    def _safe_pct_change(baseline: float | None, target: float | None) -> float | None:
        if baseline is None or target is None or abs(baseline) <= 1e-9:
            return None
        return round(((target - baseline) / abs(baseline)) * 100.0, 2)
