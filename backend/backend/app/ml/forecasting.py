"""Time-series forecasting engine: Linear Trend, Exponential Smoothing, and ARIMA."""

from __future__ import annotations

import warnings
from typing import Any

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from fastapi import HTTPException, status
from sklearn.metrics import mean_absolute_error, root_mean_squared_error
from statsmodels.tsa.arima.model import ARIMA
from statsmodels.tsa.holtwinters import ExponentialSmoothing, SimpleExpSmoothing

from app.utils.dataframe_utils import make_json_safe


def _safe_mape(y_true: np.ndarray, y_pred: np.ndarray) -> float | None:
    mask = np.abs(y_true) > 1e-9
    if not mask.any():
        return None
    return round(float(np.mean(np.abs((y_true[mask] - y_pred[mask]) / y_true[mask])) * 100.0), 2)


def run_time_series_forecast(
    df: pd.DataFrame,
    *,
    date_column: str,
    target_column: str,
    horizon: int = 6,
    aggregation: str = "sum",
    preferred_algorithm: str = "auto",
) -> dict[str, Any]:
    """Perform chronological train/test evaluation across Linear Trend, Exponential Smoothing, and ARIMA."""
    if date_column not in df.columns or target_column not in df.columns:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Specified date_column or target_column does not exist in dataset.",
        )

    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        dates = pd.to_datetime(df[date_column], errors="coerce")
    values = pd.to_numeric(df[target_column], errors="coerce")
    ts_raw = pd.DataFrame({"date": dates, "value": values}).dropna().sort_values("date")

    if ts_raw.empty:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No valid date/value observations found for forecasting.",
        )

    span_days = int((ts_raw["date"].max() - ts_raw["date"].min()).days)
    if span_days >= 120:
        freq, offset_unit, period_fmt = "MS", "months", "%Y-%m-%d"
    elif span_days >= 28:
        freq, offset_unit, period_fmt = "W-MON", "weeks", "%Y-%m-%d"
    else:
        freq, offset_unit, period_fmt = "D", "days", "%Y-%m-%d"

    ts_indexed = ts_raw.set_index("date")["value"]
    agg_fn = aggregation if aggregation in {"sum", "mean", "median"} else "sum"
    series = getattr(ts_indexed.resample(freq), agg_fn)()
    counts = ts_indexed.resample(freq).count()
    series = series[counts > 0]

    if len(series) < 6:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Forecasting requires at least 6 aggregated chronological periods; found {len(series)}.",
        )

    # Strict chronological train-test split (no random shuffle to prevent leakage)
    test_len = max(2, min(6, int(round(len(series) * 0.2))))
    train_len = len(series) - test_len
    if train_len < 4:
        train_len = len(series) - 2
        test_len = 2

    y_all = series.to_numpy(dtype=float)
    y_train = y_all[:train_len]
    y_test = y_all[train_len:]

    candidates: list[dict[str, Any]] = []
    skipped_notes: list[str] = []

    # 1. Linear Trend Forecaster
    if preferred_algorithm in ("auto", "linear_trend"):
        x_tr = np.arange(len(y_train), dtype=float)
        slope, intercept = np.polyfit(x_tr, y_train, 1)
        x_te = np.arange(len(y_train), len(y_all), dtype=float)
        test_pred = slope * x_te + intercept
        candidates.append(
            {
                "algorithm": "linear_trend",
                "display_name": "Linear Trend Forecasting",
                "test_pred": test_pred,
                "metrics": {
                    "mae": round(float(mean_absolute_error(y_test, test_pred)), 4),
                    "rmse": round(float(root_mean_squared_error(y_test, test_pred)), 4),
                    "mape_pct": _safe_mape(y_test, test_pred),
                },
            }
        )

    # 2. Exponential Smoothing
    if preferred_algorithm in ("auto", "exponential_smoothing"):
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                if len(y_train) >= 6:
                    es_fit = ExponentialSmoothing(
                        y_train, trend="add", damped_trend=True, initialization_method="estimated"
                    ).fit(optimized=True)
                else:
                    es_fit = SimpleExpSmoothing(y_train, initialization_method="estimated").fit(optimized=True)
                test_pred = np.asarray(es_fit.forecast(test_len), dtype=float)
            if np.all(np.isfinite(test_pred)):
                candidates.append(
                    {
                        "algorithm": "exponential_smoothing",
                        "display_name": "Exponential Smoothing (Holt Damped)",
                        "test_pred": test_pred,
                        "metrics": {
                            "mae": round(float(mean_absolute_error(y_test, test_pred)), 4),
                            "rmse": round(float(root_mean_squared_error(y_test, test_pred)), 4),
                            "mape_pct": _safe_mape(y_test, test_pred),
                        },
                    }
                )
        except Exception as exc:
            skipped_notes.append(f"Exponential smoothing skipped: {exc}")

    # 3. ARIMA (requires >= 10 training periods for stable parameter estimation)
    if preferred_algorithm in ("auto", "arima"):
        if len(y_train) >= 10:
            try:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    arima_fit = ARIMA(y_train, order=(1, 1, 1)).fit()
                    test_pred = np.asarray(arima_fit.forecast(steps=test_len), dtype=float)
                if np.all(np.isfinite(test_pred)):
                    candidates.append(
                        {
                            "algorithm": "arima",
                            "display_name": "ARIMA(1,1,1)",
                            "test_pred": test_pred,
                            "metrics": {
                                "mae": round(float(mean_absolute_error(y_test, test_pred)), 4),
                                "rmse": round(float(root_mean_squared_error(y_test, test_pred)), 4),
                                "mape_pct": _safe_mape(y_test, test_pred),
                            },
                        }
                    )
            except Exception as exc:
                skipped_notes.append(f"ARIMA(1,1,1) skipped due to series properties: {exc}")
        else:
            skipped_notes.append(
                f"ARIMA requires at least 10 historical training periods (found {len(y_train)})."
            )

    if not candidates:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No forecasting models succeeded on the provided time series.",
        )

    candidates.sort(key=lambda c: c["metrics"]["rmse"])
    best = candidates[0]
    best_algo = best["algorithm"]

    # Refit winning forecasting methodology on full chronological history for future horizon
    future_preds, lower_95, upper_95 = _forecast_future(
        y_all, algo=best_algo, horizon=horizon, holdout_rmse=best["metrics"]["rmse"]
    )

    last_dt = series.index[-1]
    future_dates = _build_future_dates(last_dt, horizon, offset_unit)

    historical_points = [
        {"period": dt.strftime(period_fmt), "actual": round(float(val), 4)}
        for dt, val in zip(series.index, y_all)
    ]
    forecast_points = [
        {
            "period": dt.strftime(period_fmt),
            "predicted_value": round(float(p), 4),
            "lower_95": round(float(lo), 4),
            "upper_95": round(float(hi), 4),
        }
        for dt, p, lo, hi in zip(future_dates, future_preds, lower_95, upper_95)
    ]

    # Build Plotly forecast chart with 95% interval shading
    fig = go.Figure()
    hist_x = [p["period"] for p in historical_points]
    hist_y = [p["actual"] for p in historical_points]
    fc_x = [p["period"] for p in forecast_points]
    fc_y = [p["predicted_value"] for p in forecast_points]
    fc_hi = [p["upper_95"] for p in forecast_points]
    fc_lo = [p["lower_95"] for p in forecast_points]

    fig.add_trace(
        go.Scatter(x=hist_x, y=hist_y, mode="lines+markers", name="Historical Actual", line={"color": "#312E81", "width": 2.5})
    )
    fig.add_trace(
        go.Scatter(
            x=[hist_x[-1]] + fc_x,
            y=[hist_y[-1]] + fc_y,
            mode="lines+markers",
            name=f"Forecast ({best['display_name']})",
            line={"color": "#0EA5E9", "width": 2.5, "dash": "dot"},
        )
    )
    fig.add_trace(
        go.Scatter(
            x=fc_x + fc_x[::-1],
            y=fc_hi + fc_lo[::-1],
            fill="toself",
            fillcolor="rgba(14, 165, 233, 0.15)",
            line={"color": "rgba(255,255,255,0)"},
            name="95% Prediction Interval",
        )
    )
    fig.update_layout(
        title=f"{target_column} Forecast ({best['display_name']})",
        xaxis_title=date_column,
        yaxis_title=target_column,
        template="plotly_white",
    )

    comparison_clean = [
        {"algorithm": c["algorithm"], "display_name": c["display_name"], "metrics": c["metrics"]}
        for c in candidates
    ]

    return make_json_safe(
        {
            "best_algorithm": best_algo,
            "best_display_name": best["display_name"],
            "best_metrics": best["metrics"],
            "comparison_results": comparison_clean,
            "granularity": offset_unit,
            "train_periods": int(train_len),
            "test_periods": int(test_len),
            "historical": historical_points,
            "forecasts": forecast_points,
            "performance_chart": fig.to_plotly_json(),
            "notes": skipped_notes,
            "model_artifact": {
                "type": "forecasting",
                "algorithm": best_algo,
                "date_column": date_column,
                "target_column": target_column,
                "granularity": offset_unit,
                "y_history": y_all.tolist(),
                "last_date": last_dt.isoformat(),
                "holdout_rmse": best["metrics"]["rmse"],
            },
        }
    )


def _forecast_future(
    y_all: np.ndarray, *, algo: str, horizon: int, holdout_rmse: float
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    if algo == "arima":
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                fit = ARIMA(y_all, order=(1, 1, 1)).fit()
                fc = fit.get_forecast(steps=horizon)
                mean = np.asarray(fc.predicted_mean, dtype=float)
                ci = np.asarray(fc.conf_int(alpha=0.05), dtype=float)
                return mean, ci[:, 0], ci[:, 1]
        except Exception:
            algo = "linear_trend"

    if algo == "exponential_smoothing":
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                if len(y_all) >= 6:
                    fit = ExponentialSmoothing(
                        y_all, trend="add", damped_trend=True, initialization_method="estimated"
                    ).fit(optimized=True)
                else:
                    fit = SimpleExpSmoothing(y_all, initialization_method="estimated").fit(optimized=True)
                mean = np.asarray(fit.forecast(horizon), dtype=float)
                steps = np.sqrt(np.arange(1, horizon + 1, dtype=float))
                margin = 1.96 * max(holdout_rmse, float(np.std(fit.resid))) * steps
                return mean, mean - margin, mean + margin
        except Exception:
            algo = "linear_trend"

    # Linear trend fallback / explicit
    x = np.arange(len(y_all), dtype=float)
    slope, intercept = np.polyfit(x, y_all, 1)
    x_f = np.arange(len(y_all), len(y_all) + horizon, dtype=float)
    mean = slope * x_f + intercept
    res_std = float(np.std(y_all - (slope * x + intercept), ddof=1)) if len(y_all) > 2 else holdout_rmse
    err_scale = max(holdout_rmse, res_std, 1e-6)
    margin = 1.96 * err_scale * np.sqrt(1.0 + (np.arange(1, horizon + 1) / max(1, len(y_all))))
    return mean, mean - margin, mean + margin


def _build_future_dates(last_dt: pd.Timestamp, horizon: int, offset_unit: str) -> list[pd.Timestamp]:
    if offset_unit == "months":
        return list(pd.date_range(start=last_dt + pd.DateOffset(months=1), periods=horizon, freq="MS"))
    if offset_unit == "weeks":
        return list(pd.date_range(start=last_dt + pd.DateOffset(weeks=1), periods=horizon, freq="W-MON"))
    return list(pd.date_range(start=last_dt + pd.DateOffset(days=1), periods=horizon, freq="D"))
