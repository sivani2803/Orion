"""Time-series trend, growth-rate, period change, and seasonality discovery service."""

from __future__ import annotations

import warnings
from typing import Any

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.tsa.seasonal import seasonal_decompose

from app.utils.dataframe_utils import (
    infer_column_semantic_type,
    is_date_like_series,
    is_identifier_candidate,
    make_json_safe,
)


class TrendService:
    """Detects temporal trends, growth/decline rates, period spikes, and seasonal patterns."""

    def analyze(
        self,
        df: pd.DataFrame,
        *,
        date_column: str | None = None,
        metric_column: str | None = None,
    ) -> dict[str, Any]:
        date_cols: list[str] = []
        numerical_cols: list[str] = []

        for col in df.columns:
            sem = infer_column_semantic_type(df[col], col)
            if sem == "datetime":
                date_cols.append(col)
            elif sem == "numerical" and not is_identifier_candidate(df[col], col, sem):
                numerical_cols.append(col)

        limitations: list[str] = []
        if date_column:
            if date_column not in df.columns:
                return make_json_safe(
                    {
                        "date_columns_detected": date_cols,
                        "trends": [],
                        "summary": f"Specified date column '{date_column}' does not exist.",
                        "limitations": [f"Unknown date column '{date_column}'."],
                    }
                )
            selected_dates = [date_column]
        else:
            selected_dates = date_cols[:1]

        if not selected_dates or not numerical_cols:
            if not selected_dates:
                limitations.append("No datetime column detected; temporal trend and seasonality analysis unavailable.")
            if not numerical_cols:
                limitations.append("No analytical numerical column available to measure over time.")
            return make_json_safe(
                {
                    "date_columns_detected": date_cols,
                    "trends": [],
                    "summary": "Time-series trend analysis requires at least one date column and one numerical column.",
                    "limitations": limitations,
                }
            )

        dt_col = selected_dates[0]
        target_metrics = [metric_column] if metric_column and metric_column in df.columns else numerical_cols[:4]

        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            parsed_dates = pd.to_datetime(df[dt_col], errors="coerce")

        valid_date_mask = parsed_dates.notna()
        if valid_date_mask.sum() < 4:
            limitations.append(f"Date column '{dt_col}' has fewer than 4 valid timestamps.")
            return make_json_safe(
                {
                    "date_columns_detected": date_cols,
                    "trends": [],
                    "summary": "Insufficient valid timestamps for trend discovery.",
                    "limitations": limitations,
                }
            )

        span_days = int((parsed_dates[valid_date_mask].max() - parsed_dates[valid_date_mask].min()).days)
        if span_days >= 120:
            freq, granularity = "MS", "monthly"
        elif span_days >= 28:
            freq, granularity = "W-MON", "weekly"
        else:
            freq, granularity = "D", "daily"

        trends: list[dict[str, Any]] = []
        for num_col in target_metrics:
            trend_item = self._analyze_single_metric(
                dates=parsed_dates[valid_date_mask],
                values=pd.to_numeric(df.loc[valid_date_mask, num_col], errors="coerce"),
                date_col=dt_col,
                metric_col=num_col,
                freq=freq,
                granularity=granularity,
            )
            if trend_item is not None:
                trends.append(trend_item)

        if not trends:
            limitations.append("Aggregated time periods were fewer than 3 points; cannot establish trend direction.")
            summary = "Insufficient chronological periods to detect reliable trends."
        else:
            inc = sum(1 for t in trends if t["direction"] == "increasing")
            dec = sum(1 for t in trends if t["direction"] == "decreasing")
            summary = (
                f"Analyzed {len(trends)} metric(s) along '{dt_col}' at {granularity} granularity: "
                f"{inc} increasing, {dec} decreasing, {len(trends) - inc - dec} stable/flat."
            )

        return make_json_safe(
            {
                "date_columns_detected": date_cols,
                "trends": trends,
                "summary": summary,
                "limitations": limitations,
            }
        )

    def _analyze_single_metric(
        self,
        *,
        dates: pd.Series,
        values: pd.Series,
        date_col: str,
        metric_col: str,
        freq: str,
        granularity: str,
    ) -> dict[str, Any] | None:
        ts_df = pd.DataFrame({"date": dates, "value": values}).dropna()
        if ts_df.empty:
            return None

        # Use sum for volume metrics, mean for rates/scores? Sum is standard, also record count.
        ts_df = ts_df.set_index("date").sort_index()
        agg_series = ts_df["value"].resample(freq).sum()
        # Drop empty trailing/leading bins that had zero records when data is sparse
        count_series = ts_df["value"].resample(freq).count()
        agg_series = agg_series[count_series > 0]

        if len(agg_series) < 3:
            return None

        y = agg_series.to_numpy(dtype=float)
        x = np.arange(len(y), dtype=float)
        if np.std(y) == 0.0:
            slope, r_val, p_val = 0.0, 0.0, 1.0
        else:
            lin = stats.linregress(x, y)
            slope = float(lin.slope)
            r_val = float(lin.rvalue)
            p_val = float(lin.pvalue)
        r_squared = round(r_val ** 2, 4)

        mean_abs = max(1e-9, float(np.mean(np.abs(y))))
        rel_slope = abs(slope) / mean_abs
        if p_val < 0.1 and rel_slope > 0.005:
            direction = "increasing" if slope > 0 else "decreasing"
        elif rel_slope > 0.02 and len(y) >= 4:
            direction = "increasing" if slope > 0 else "decreasing"
        else:
            direction = "stable"

        first_val, last_val = float(y[0]), float(y[-1])
        overall_change_pct = (
            round(((last_val - first_val) / abs(first_val)) * 100.0, 2)
            if abs(first_val) > 1e-9
            else None
        )

        # Period-over-period percentage changes
        pct_changes: list[float] = []
        significant_changes: list[dict[str, Any]] = []
        period_labels = [idx.strftime("%Y-%m-%d") for idx in agg_series.index]

        for i in range(1, len(y)):
            prev_v, curr_v = float(y[i - 1]), float(y[i])
            if abs(prev_v) > 1e-9:
                chg = ((curr_v - prev_v) / abs(prev_v)) * 100.0
                pct_changes.append(chg)
            else:
                pct_changes.append(0.0)

        avg_period_growth = round(float(np.mean(pct_changes)), 2) if pct_changes else None

        if len(pct_changes) >= 3:
            chg_arr = np.array(pct_changes, dtype=float)
            chg_std = float(np.std(chg_arr, ddof=1))
            chg_mean = float(np.mean(chg_arr))
            for idx_p, chg in enumerate(pct_changes):
                is_sig = (abs(chg - chg_mean) >= 1.5 * chg_std and abs(chg) >= 10.0) if chg_std > 0 else False
                if is_sig:
                    significant_changes.append(
                        {
                            "period": period_labels[idx_p + 1],
                            "previous_period": period_labels[idx_p],
                            "previous_value": round(float(y[idx_p]), 4),
                            "current_value": round(float(y[idx_p + 1]), 4),
                            "change_pct": round(float(chg), 2),
                        }
                    )

        max_pos = int(np.argmax(y))
        min_pos = int(np.argmin(y))

        # Seasonality analysis when enough regular observations exist
        seasonality = self._detect_seasonality(agg_series, granularity)

        time_series_points = [
            {"period": period_labels[i], "value": round(float(y[i]), 4)}
            for i in range(len(y))
        ]

        interp = (
            f"'{metric_col}' exhibits a {direction} trend across {len(y)} {granularity} periods "
            f"(slope={slope:.2f}/period, R^2={r_squared:.3f}"
            + (f", overall change={overall_change_pct:+.2f}%)." if overall_change_pct is not None else ").")
        )

        return {
            "date_column": date_col,
            "metric_column": metric_col,
            "granularity": granularity,
            "periods_count": int(len(y)),
            "direction": direction,
            "slope": round(slope, 4),
            "p_value": round(p_val, 6) if np.isfinite(p_val) else None,
            "r_squared": r_squared,
            "overall_change_pct": overall_change_pct,
            "average_period_growth_pct": avg_period_growth,
            "highest_period": {"period": period_labels[max_pos], "value": round(float(y[max_pos]), 4)},
            "lowest_period": {"period": period_labels[min_pos], "value": round(float(y[min_pos]), 4)},
            "significant_period_changes": significant_changes[:10],
            "seasonality": seasonality,
            "time_series": time_series_points,
            "interpretation": interp,
        }

    def _detect_seasonality(self, agg_series: pd.Series, granularity: str) -> dict[str, Any]:
        period_map = {"monthly": 12, "weekly": 4, "daily": 7}
        period = period_map.get(granularity, 7)

        if len(agg_series) < 2 * period:
            return {
                "detected": False,
                "reason": f"Requires at least {2 * period} {granularity} periods for seasonal decomposition (found {len(agg_series)}).",
            }

        try:
            filled = agg_series.asfreq(agg_series.index.freqstr or None)
            if filled.isna().sum() > len(filled) * 0.25:
                return {
                    "detected": False,
                    "reason": "Time series has too many missing calendar intervals for seasonal decomposition.",
                }
            filled = filled.interpolate(method="linear").ffill().bfill()
            decomp = seasonal_decompose(filled, model="additive", period=period, extrapolate_trend="period")
            seasonal = decomp.seasonal.dropna()
            resid = decomp.resid.dropna()
            denom = float(np.var(seasonal + resid))
            strength = max(0.0, 1.0 - float(np.var(resid)) / denom) if denom > 1e-9 else 0.0
            detected = bool(strength >= 0.30)
            return {
                "detected": detected,
                "period": period,
                "seasonal_strength": round(strength, 4),
                "interpretation": (
                    f"Recurring {granularity} seasonal pattern detected (period={period}, strength={strength:.2f})."
                    if detected
                    else f"No strong seasonal cycle detected at period={period} (strength={strength:.2f})."
                ),
            }
        except Exception as exc:
            return {"detected": False, "reason": f"Seasonal decomposition unavailable: {exc}"}
