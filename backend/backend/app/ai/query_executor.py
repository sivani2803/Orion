"""Safe, deterministic Pandas execution engine for validated QueryPlan objects."""

from __future__ import annotations

import warnings
from typing import Any

import numpy as np
import pandas as pd

from app.schemas.assistant import PlanFilter, QueryPlan
from app.schemas.visualization import VisualizationGenerateRequest
from app.services.anomaly_service import AnomalyService
from app.services.correlation_service import CorrelationService
from app.services.profiling_service import ProfilingService
from app.services.statistics_service import StatisticsService
from app.services.trend_service import TrendService
from app.services.visualization_service import VisualizationService
from app.utils.dataframe_utils import dataframe_to_records, make_json_safe


class QueryExecutor:
    """Executes approved Pandas/SciPy/Statsmodels analytics without eval() or exec()."""

    def __init__(self) -> None:
        self.stats_service = StatisticsService()
        self.corr_service = CorrelationService()
        self.anomaly_service = AnomalyService()
        self.trend_service = TrendService()
        self.profiling_service = ProfilingService()
        self.viz_service = VisualizationService()

    def execute(
        self, plan: QueryPlan, df: pd.DataFrame
    ) -> tuple[dict[str, Any], dict[str, Any] | None]:
        """Run validated plan and return (computed_result, optional_visualization)."""
        filtered = self._apply_filters(df, plan.filters)
        if filtered.empty:
            return make_json_safe(
                {
                    "operation": plan.operation,
                    "row_count": 0,
                    "message": "No records matched the applied filters.",
                    "records": [],
                }
            ), None

        op = plan.operation
        viz_payload: dict[str, Any] | None = None

        if op == "summary":
            profile = self.profiling_service.profile_dataframe(filtered)["profile_summary"]
            stats_summary = self.stats_service.analyze(filtered)
            result = {
                "operation": "summary",
                "dimensions": profile["dimensions"],
                "quality_assessment": profile["quality_assessment"],
                "column_types": profile["column_type_summary"],
                "top_grouped_findings": stats_summary.get("grouped_aggregations", [])[:2],
                "numerical_highlights": {
                    col: {
                        "mean": val.get("mean"),
                        "median": val.get("median"),
                        "min": val.get("min"),
                        "max": val.get("max"),
                    }
                    for col, val in list(stats_summary.get("numerical_statistics", {}).items())[:5]
                },
            }
            recs = self.viz_service.recommend(filtered)
            if recs:
                r0 = recs[0]
                viz_payload = self._safe_viz(
                    filtered,
                    chart_type=r0.chart_type,
                    x_axis=r0.x_axis,
                    y_axis=r0.y_axis,
                    aggregation=r0.aggregation,
                    title=r0.title,
                )
            return make_json_safe(result), viz_payload

        if op == "anomaly":
            anom = self.anomaly_service.detect(filtered)
            if plan.target_column:
                viz_payload = self._safe_viz(
                    filtered,
                    chart_type="box",
                    x_axis=plan.group_by,
                    y_axis=plan.target_column,
                    aggregation="none",
                    title=f"Outlier Distribution of {plan.target_column}",
                )
            return make_json_safe({"operation": "anomaly", **anom}), viz_payload

        if op == "correlation":
            corr = self.corr_service.analyze(filtered)
            if plan.target_column and plan.secondary_column:
                viz_payload = self._safe_viz(
                    filtered,
                    chart_type="scatter",
                    x_axis=plan.target_column,
                    y_axis=plan.secondary_column,
                    aggregation="none",
                    title=f"{plan.target_column} vs. {plan.secondary_column}",
                )
            elif len(corr.get("columns", [])) >= 2:
                viz_payload = self._safe_viz(
                    filtered,
                    chart_type="heatmap",
                    aggregation="none",
                    title="Correlation Heatmap",
                )
            return make_json_safe({"operation": "correlation", **corr}), viz_payload

        if op == "trend":
            trend = self.trend_service.analyze(
                filtered, date_column=plan.date_column, metric_column=plan.target_column
            )
            if plan.date_column and plan.target_column:
                viz_payload = self._safe_viz(
                    filtered,
                    chart_type="line",
                    x_axis=plan.date_column,
                    y_axis=plan.target_column,
                    aggregation="sum",
                    title=f"{plan.target_column} Trend Over {plan.date_column}",
                )
            return make_json_safe({"operation": "trend", **trend}), viz_payload

        if op == "forecast":
            forecast_res = self._quick_forecast(
                filtered,
                date_col=plan.date_column,
                target_col=plan.target_column,
                horizon=plan.forecast_periods,
            )
            if plan.date_column and plan.target_column:
                viz_payload = self._safe_viz(
                    filtered,
                    chart_type="line",
                    x_axis=plan.date_column,
                    y_axis=plan.target_column,
                    aggregation="sum",
                    title=f"Historical {plan.target_column} Preceding Forecast",
                )
            return make_json_safe({"operation": "forecast", **forecast_res}), viz_payload

        if op == "compare":
            comp_res, comp_viz = self._execute_comparison(filtered, plan)
            return make_json_safe(comp_res), comp_viz

        if op == "rank" and not plan.group_by:
            target = plan.target_column
            work = filtered.copy()
            work[target] = pd.to_numeric(work[target], errors="coerce")
            work = work.dropna(subset=[target]).sort_values(
                by=target, ascending=(plan.sort_order == "asc")
            )
            top_rows = work.head(plan.limit)
            return make_json_safe(
                {
                    "operation": "rank",
                    "target_column": target,
                    "sort_order": plan.sort_order,
                    "records": dataframe_to_records(top_rows),
                }
            ), None

        # Standard aggregation: sum, mean, median, count, min, max, filter
        target = plan.target_column
        group_col = plan.group_by

        if group_col:
            if op == "count" or target is None:
                grouped = (
                    filtered.groupby(group_col, dropna=False)
                    .size()
                    .reset_index(name="value")
                    .sort_values("value", ascending=(plan.sort_order == "asc"))
                )
                metric_label = "count"
            else:
                work = filtered[[group_col, target]].copy()
                work[target] = pd.to_numeric(work[target], errors="coerce")
                work = work.dropna(subset=[target])
                agg_fn = op if op in {"sum", "mean", "median", "min", "max"} else "sum"
                grouped = (
                    work.groupby(group_col, dropna=False)[target]
                    .agg(agg_fn)
                    .reset_index(name="value")
                    .sort_values("value", ascending=(plan.sort_order == "asc"))
                )
                metric_label = f"{agg_fn}({target})"

            top_grouped = grouped.head(plan.limit)
            rows_out = [
                {group_col: str(row[group_col]), "value": round(float(row["value"]), 4)}
                for _, row in top_grouped.iterrows()
            ]
            viz_payload = self._safe_viz(
                filtered,
                chart_type="bar",
                x_axis=group_col,
                y_axis=target,
                aggregation=op if op in {"sum", "mean", "median", "count", "min", "max"} else "sum",
                sort_by="y",
                sort_order=plan.sort_order,
                limit=plan.limit,
                title=f"{metric_label} by {group_col}",
            )
            return make_json_safe(
                {
                    "operation": op,
                    "target_column": target,
                    "group_by": group_col,
                    "rows_evaluated": int(len(filtered)),
                    "top_result": rows_out[0] if rows_out else None,
                    "grouped_results": rows_out,
                }
            ), viz_payload

        # Un-grouped scalar aggregation or filtered count
        if op == "count" or op == "filter" or target is None:
            result = {
                "operation": op,
                "row_count": int(len(filtered)),
                "sample_records": dataframe_to_records(filtered.head(plan.limit)),
            }
            return make_json_safe(result), None

        series = pd.to_numeric(filtered[target], errors="coerce").dropna()
        if series.empty:
            return make_json_safe({"operation": op, "target_column": target, "value": None, "count": 0}), None

        agg_map = {
            "sum": float(series.sum()),
            "mean": float(series.mean()),
            "median": float(series.median()),
            "min": float(series.min()),
            "max": float(series.max()),
        }
        val = agg_map.get(op, float(series.mean()))
        viz_payload = self._safe_viz(
            filtered,
            chart_type="histogram",
            x_axis=target,
            aggregation="none",
            title=f"Distribution of {target}",
        )
        return make_json_safe(
            {
                "operation": op,
                "target_column": target,
                "count": int(len(series)),
                "value": round(val, 4),
                "mean": round(float(series.mean()), 4),
                "median": round(float(series.median()), 4),
                "min": round(float(series.min()), 4),
                "max": round(float(series.max()), 4),
            }
        ), viz_payload

    def _apply_filters(self, df: pd.DataFrame, filters: list[PlanFilter]) -> pd.DataFrame:
        working = df.copy()
        for flt in filters:
            col = working[flt.column]
            op = flt.operator
            val = flt.value
            if op == "year_eq":
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore", UserWarning)
                    dt = pd.to_datetime(col, errors="coerce")
                working = working[dt.dt.year == int(val)]
            elif op == "contains":
                working = working[col.astype(str).str.contains(str(val), case=False, na=False, regex=False)]
            elif op == "in":
                vals = val if isinstance(val, list) else [val]
                working = working[col.astype(str).isin([str(v) for v in vals])]
            elif op in ("eq", "ne"):
                left = col.astype(str).str.strip().str.lower()
                right = str(val).strip().lower()
                working = working[left == right] if op == "eq" else working[left != right]
            elif op in ("gt", "gte", "lt", "lte"):
                num_col = pd.to_numeric(col, errors="coerce")
                num_val = float(val)
                if op == "gt":
                    working = working[num_col > num_val]
                elif op == "gte":
                    working = working[num_col >= num_val]
                elif op == "lt":
                    working = working[num_col < num_val]
                else:
                    working = working[num_col <= num_val]
        return working

    def _execute_comparison(
        self, df: pd.DataFrame, plan: QueryPlan
    ) -> tuple[dict[str, Any], dict[str, Any] | None]:
        target = plan.target_column
        if plan.date_column and plan.compare_values and target:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", UserWarning)
                dt = pd.to_datetime(df[plan.date_column], errors="coerce")
            work = df.copy()
            work["_year"] = dt.dt.year.astype("Int64").astype(str)
            work[target] = pd.to_numeric(work[target], errors="coerce")
            work = work[work["_year"].isin([str(y) for y in plan.compare_values])].dropna(subset=[target])
            grouped = (
                work.groupby("_year")[target]
                .agg(["count", "sum", "mean"])
                .reset_index()
                .sort_values("_year")
            )
            rows = grouped.to_dict(orient="records")
            diff_summary = {}
            if len(rows) >= 2:
                v0, v1 = float(rows[0]["sum"]), float(rows[-1]["sum"])
                abs_diff = v1 - v0
                pct_diff = ((abs_diff / abs(v0)) * 100.0) if abs(v0) > 1e-9 else None
                diff_summary = {
                    "from_period": rows[0]["_year"],
                    "to_period": rows[-1]["_year"],
                    "absolute_difference": round(abs_diff, 4),
                    "percentage_change": round(pct_diff, 2) if pct_diff is not None else None,
                }
            return {
                "operation": "compare",
                "dimension": f"year({plan.date_column})",
                "metric": target,
                "periods": rows,
                "difference": diff_summary,
            }, None

        if plan.group_by and target:
            work = df[[plan.group_by, target]].copy()
            work[target] = pd.to_numeric(work[target], errors="coerce")
            work = work.dropna(subset=[target])
            if plan.compare_values:
                lower_targets = {str(v).strip().lower() for v in plan.compare_values}
                work = work[work[plan.group_by].astype(str).str.strip().str.lower().isin(lower_targets)]
            grouped = (
                work.groupby(plan.group_by)[target]
                .agg(["count", "sum", "mean", "median"])
                .reset_index()
                .sort_values("sum", ascending=False)
                .head(plan.limit)
            )
            viz_payload = self._safe_viz(
                work if not work.empty else df,
                chart_type="bar",
                x_axis=plan.group_by,
                y_axis=target,
                aggregation="sum",
                sort_by="y",
                sort_order="desc",
                title=f"Comparison of {target} by {plan.group_by}",
            )
            return {
                "operation": "compare",
                "dimension": plan.group_by,
                "metric": target,
                "groups": grouped.to_dict(orient="records"),
            }, viz_payload

        return {"operation": "compare", "message": "Specify a category or time dimension to compare."}, None

    def _quick_forecast(
        self,
        df: pd.DataFrame,
        *,
        date_col: str | None,
        target_col: str | None,
        horizon: int,
    ) -> dict[str, Any]:
        if not date_col or not target_col:
            return {"message": "Both date column and numerical target column are required for forecasting."}

        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            dates = pd.to_datetime(df[date_col], errors="coerce")
        vals = pd.to_numeric(df[target_col], errors="coerce")
        ts = pd.DataFrame({"date": dates, "value": vals}).dropna().set_index("date").sort_index()
        if ts.empty:
            return {"message": "No valid historical points found for forecasting."}

        monthly = ts["value"].resample("MS").sum()
        counts = ts["value"].resample("MS").count()
        monthly = monthly[counts > 0]
        if len(monthly) < 3:
            return {"message": f"Only {len(monthly)} historical periods available; at least 3 required for trend projection."}

        y = monthly.to_numpy(dtype=float)
        x = np.arange(len(y), dtype=float)
        slope, intercept = np.polyfit(x, y, 1)
        residuals = y - (slope * x + intercept)
        rmse = float(np.sqrt(np.mean(residuals ** 2)))

        last_date = monthly.index[-1]
        future_dates = pd.date_range(start=last_date + pd.DateOffset(months=1), periods=horizon, freq="MS")
        forecasts = []
        for idx_h, dt in enumerate(future_dates):
            x_future = float(len(y) + idx_h)
            pred = float(slope * x_future + intercept)
            margin = 1.96 * rmse
            forecasts.append(
                {
                    "period": dt.strftime("%Y-%m"),
                    "predicted_value": round(pred, 4),
                    "lower_95": round(pred - margin, 4),
                    "upper_95": round(pred + margin, 4),
                }
            )
        return {
            "method": "Chronological Linear Trend Forecast",
            "date_column": date_col,
            "target_column": target_col,
            "historical_periods": int(len(y)),
            "last_observed_period": last_date.strftime("%Y-%m"),
            "last_observed_value": round(float(y[-1]), 4),
            "forecasts": forecasts,
            "limitations": "Quick linear projection extrapolates historical trend without external covariates.",
        }

    def _safe_viz(
        self,
        df: pd.DataFrame,
        *,
        chart_type: str,
        x_axis: str | None = None,
        y_axis: str | None = None,
        aggregation: str = "sum",
        sort_by: str = "none",
        sort_order: str = "desc",
        limit: int = 15,
        title: str | None = None,
    ) -> dict[str, Any] | None:
        try:
            req = VisualizationGenerateRequest(
                chart_type=chart_type,  # type: ignore[arg-type]
                x_axis=x_axis,
                y_axis=y_axis,
                aggregation=aggregation,  # type: ignore[arg-type]
                sort_by=sort_by,  # type: ignore[arg-type]
                sort_order=sort_order,  # type: ignore[arg-type]
                limit=limit,
                title=title,
                save_to_history=False,
            )
            return self.viz_service.generate(df, req)
        except Exception:
            return None
