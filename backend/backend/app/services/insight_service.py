"""Automated pattern discovery engine synthesizing verified statistical insights."""

from __future__ import annotations

from typing import Any

import pandas as pd

from app.services.anomaly_service import AnomalyService
from app.services.correlation_service import CorrelationService
from app.services.statistics_service import StatisticsService
from app.services.trend_service import TrendService
from app.utils.dataframe_utils import make_json_safe


class InsightService:
    """Discovers evidence-backed patterns, extremes, trends, relationships, and anomalies."""

    def __init__(
        self,
        stats_service: StatisticsService | None = None,
        corr_service: CorrelationService | None = None,
        anomaly_service: AnomalyService | None = None,
        trend_service: TrendService | None = None,
    ) -> None:
        self.stats_service = stats_service or StatisticsService()
        self.corr_service = corr_service or CorrelationService()
        self.anomaly_service = anomaly_service or AnomalyService()
        self.trend_service = trend_service or TrendService()

    def discover_insights(
        self,
        df: pd.DataFrame,
        *,
        stats_result: dict[str, Any] | None = None,
        corr_result: dict[str, Any] | None = None,
        anomaly_result: dict[str, Any] | None = None,
        trend_result: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        stats_data = stats_result or self.stats_service.analyze(df)
        corr_data = corr_result or self.corr_service.analyze(df)
        anomaly_data = anomaly_result or self.anomaly_service.detect(df)
        trend_data = trend_result or self.trend_service.analyze(df)

        insights: list[dict[str, Any]] = []

        # 1. Trend & seasonality insights
        for trend in trend_data.get("trends", []):
            direction = trend["direction"]
            metric = trend["metric_column"]
            date_col = trend["date_column"]
            if direction in ("increasing", "decreasing"):
                change_pct = trend.get("overall_change_pct")
                change_desc = f" ({change_pct:+.2f}% overall change)" if change_pct is not None else ""
                p_val = trend.get("p_value")
                sig_score = min(0.99, max(0.35, float(trend.get("r_squared", 0.5))))
                insights.append(
                    {
                        "title": f"{direction.title()} trend in {metric} over time",
                        "insight_type": "trend",
                        "description": (
                            f"Aggregated {trend['granularity']} {metric} shows a {direction} trajectory "
                            f"across {trend['periods_count']} periods{change_desc}, with slope {trend['slope']}/period "
                            f"and R²={trend['r_squared']}."
                        ),
                        "evidence": {
                            "granularity": trend["granularity"],
                            "periods_count": trend["periods_count"],
                            "slope": trend["slope"],
                            "r_squared": trend["r_squared"],
                            "p_value": p_val,
                            "overall_change_pct": change_pct,
                            "highest_period": trend.get("highest_period"),
                            "lowest_period": trend.get("lowest_period"),
                        },
                        "methodology": "Ordinary Least Squares linear regression over chronological period index",
                        "relevant_columns": [date_col, metric],
                        "recommended_visualization": {
                            "chart_type": "line",
                            "x_axis": date_col,
                            "y_axis": metric,
                            "aggregation": "sum",
                            "title": f"{metric} Over Time ({trend['granularity'].title()})",
                        },
                        "limitations": (
                            "Linear trend summarizes net direction across the observed span and does not "
                            "account for external confounders or structural breaks."
                        ),
                        "significance_score": round(sig_score, 4),
                    }
                )

            season = trend.get("seasonality") or {}
            if season.get("detected"):
                insights.append(
                    {
                        "title": f"Seasonal cycle detected in {metric}",
                        "insight_type": "seasonality",
                        "description": season.get("interpretation", "Recurring seasonal fluctuation identified."),
                        "evidence": {
                            "period": season.get("period"),
                            "seasonal_strength": season.get("seasonal_strength"),
                        },
                        "methodology": "Additive time-series seasonal decomposition",
                        "relevant_columns": [date_col, metric],
                        "recommended_visualization": {
                            "chart_type": "area",
                            "x_axis": date_col,
                            "y_axis": metric,
                            "aggregation": "sum",
                            "title": f"Seasonal Pattern of {metric}",
                        },
                        "limitations": "Seasonal decomposition assumes consistent calendar intervals and stable cycle length.",
                        "significance_score": round(float(season.get("seasonal_strength", 0.5)), 4),
                    }
                )

            for p_chg in trend.get("significant_period_changes", [])[:2]:
                chg_pct = p_chg["change_pct"]
                verb = "spike" if chg_pct > 0 else "drop"
                insights.append(
                    {
                        "title": f"Notable period-over-period {verb} in {metric} ({p_chg['period']})",
                        "insight_type": "period_change",
                        "description": (
                            f"{metric} changed by {chg_pct:+.2f}% from {p_chg['previous_period']} "
                            f"({p_chg['previous_value']}) to {p_chg['period']} ({p_chg['current_value']})."
                        ),
                        "evidence": p_chg,
                        "methodology": "Period-over-period percentage change z-score screening (>= 1.5 SD)",
                        "relevant_columns": [date_col, metric],
                        "recommended_visualization": {
                            "chart_type": "bar",
                            "x_axis": date_col,
                            "y_axis": metric,
                            "aggregation": "sum",
                            "title": f"Period Shifts in {metric}",
                        },
                        "limitations": "Single-period jumps may reflect partial reporting windows or one-off events.",
                        "significance_score": round(min(0.95, abs(chg_pct) / 100.0 + 0.3), 4),
                    }
                )

        # 2. Highest and lowest performing categories
        for grp in stats_data.get("grouped_aggregations", [])[:3]:
            groups = grp.get("groups", [])
            if len(groups) < 2:
                continue
            top_g = groups[0]
            bottom_g = groups[-1]
            cat_col = grp["group_by"]
            metric_col = grp["metric"]
            total_sum = sum(abs(g["sum"]) for g in groups) or 1.0
            top_share = round((abs(top_g["sum"]) / total_sum) * 100.0, 2)
            insights.append(
                {
                    "title": f"Top vs. lowest performing {cat_col} by {metric_col}",
                    "insight_type": "category_performance",
                    "description": (
                        f"'{top_g['category']}' leads {cat_col} with total {metric_col} of {top_g['sum']} "
                        f"(mean={top_g['mean']}, {top_share}% of top groups), whereas '{bottom_g['category']}' "
                        f"ranks lowest at {bottom_g['sum']} (mean={bottom_g['mean']})."
                    ),
                    "evidence": {
                        "top_category": top_g,
                        "lowest_category": bottom_g,
                        "group_count_evaluated": len(groups),
                        "top_share_pct": top_share,
                    },
                    "methodology": "Grouped aggregation sorted by category sum and mean comparison",
                    "relevant_columns": [cat_col, metric_col],
                    "recommended_visualization": {
                        "chart_type": "bar",
                        "x_axis": cat_col,
                        "y_axis": metric_col,
                        "aggregation": "sum",
                        "title": f"{metric_col} by {cat_col}",
                    },
                    "limitations": "Totals depend on group sample counts; compare alongside group means and counts.",
                    "significance_score": round(min(0.95, max(0.35, top_share / 100.0 + 0.25)), 4),
                }
            )

        # 3. Correlation relationships
        for pair in corr_data.get("top_relationships", [])[:4]:
            r_val = pair.get("pearson_r")
            if r_val is None or abs(r_val) < 0.4:
                continue
            col_a, col_b = pair["column_a"], pair["column_b"]
            insights.append(
                {
                    "title": f"{pair['strength'].title()} {pair['direction']} correlation between {col_a} and {col_b}",
                    "insight_type": "correlation",
                    "description": pair["interpretation"],
                    "evidence": {
                        "pearson_r": r_val,
                        "pearson_p_value": pair.get("pearson_p_value"),
                        "spearman_rho": pair.get("spearman_rho"),
                        "spearman_p_value": pair.get("spearman_p_value"),
                    },
                    "methodology": "Pearson linear correlation and Spearman rank correlation",
                    "relevant_columns": [col_a, col_b],
                    "recommended_visualization": {
                        "chart_type": "scatter",
                        "x_axis": col_a,
                        "y_axis": col_b,
                        "aggregation": "none",
                        "title": f"{col_a} vs. {col_b}",
                    },
                    "limitations": corr_data["causation_disclaimer"],
                    "significance_score": round(min(0.99, abs(r_val)), 4),
                }
            )

        # 4. Distribution skewness insights
        for col, cstat in stats_data.get("numerical_statistics", {}).items():
            skew = cstat.get("skewness")
            if skew is not None and abs(skew) >= 1.25:
                skew_dir = "positively (right)" if skew > 0 else "negatively (left)"
                insights.append(
                    {
                        "title": f"Skewed distribution observed in {col}",
                        "insight_type": "distribution",
                        "description": (
                            f"'{col}' is strongly {skew_dir} skewed (skewness={skew}), with mean={cstat['mean']} "
                            f"versus median={cstat['median']} and IQR={cstat['iqr']}."
                        ),
                        "evidence": {
                            "mean": cstat["mean"],
                            "median": cstat["median"],
                            "std": cstat["std"],
                            "iqr": cstat["iqr"],
                            "skewness": skew,
                            "kurtosis": cstat.get("kurtosis"),
                        },
                        "methodology": "Sample skewness and quantile comparison (mean vs. median)",
                        "relevant_columns": [col],
                        "recommended_visualization": {
                            "chart_type": "histogram",
                            "x_axis": col,
                            "y_axis": None,
                            "aggregation": "none",
                            "title": f"Distribution of {col}",
                        },
                        "limitations": "High skewness can distort arithmetic means and linear model residuals.",
                        "significance_score": round(min(0.90, abs(skew) / 4.0 + 0.3), 4),
                    }
                )

        # 5. Anomaly insights
        univariate = anomaly_data.get("univariate_anomalies", {})
        for col, udata in list(univariate.items())[:3]:
            total_u = udata.get("total_unique_anomalies", 0)
            if total_u <= 0:
                continue
            rows_n = max(1, anomaly_data.get("total_rows_analyzed", 1))
            anom_pct = round((total_u / rows_n) * 100.0, 2)
            insights.append(
                {
                    "title": f"Unusual observations detected in {col}",
                    "insight_type": "anomaly",
                    "description": (
                        f"Identified {total_u} anomalous observation(s) ({anom_pct}% of rows) in '{col}' "
                        f"({udata['iqr_anomaly_count']} via 1.5x IQR bounds, {udata['zscore_anomaly_count']} via |Z| >= 3.0)."
                    ),
                    "evidence": {
                        "total_anomalies": total_u,
                        "anomaly_percentage": anom_pct,
                        "iqr_bounds": udata.get("iqr_bounds"),
                        "examples": udata.get("examples", [])[:5],
                    },
                    "methodology": "1.5x Interquartile Range (IQR) fences and Z-score (>= 3.0 SD)",
                    "relevant_columns": [col],
                    "recommended_visualization": {
                        "chart_type": "box",
                        "x_axis": None,
                        "y_axis": col,
                        "aggregation": "none",
                        "title": f"Outlier Spread in {col}",
                    },
                    "limitations": "Outliers may be legitimate extreme cases rather than measurement or entry errors.",
                    "significance_score": round(min(0.92, anom_pct / 20.0 + 0.35), 4),
                }
            )

        mv = anomaly_data.get("multivariate_anomalies", {})
        if mv.get("applied") and mv.get("anomaly_count", 0) > 0:
            insights.append(
                {
                    "title": "Multivariate record anomalies detected via Isolation Forest",
                    "insight_type": "anomaly",
                    "description": (
                        f"Isolation Forest flagged {mv['anomaly_count']} multivariate outlier record(s) "
                        f"({mv['anomaly_percentage']}% of complete rows) across {len(mv['features_used'])} numerical features."
                    ),
                    "evidence": {
                        "anomaly_count": mv["anomaly_count"],
                        "anomaly_percentage": mv["anomaly_percentage"],
                        "features_used": mv["features_used"],
                        "top_examples": mv.get("examples", [])[:5],
                    },
                    "methodology": "Standardized Isolation Forest unsupervised anomaly scoring",
                    "relevant_columns": mv["features_used"],
                    "recommended_visualization": {
                        "chart_type": "scatter",
                        "x_axis": mv["features_used"][0],
                        "y_axis": mv["features_used"][1],
                        "aggregation": "none",
                        "title": f"Multivariate Feature Space ({mv['features_used'][0]} vs {mv['features_used'][1]})",
                    },
                    "limitations": "Isolation Forest operates only on rows with complete numerical values and assumes continuous feature geometry.",
                    "significance_score": round(min(0.93, mv["anomaly_percentage"] / 20.0 + 0.4), 4),
                }
            )

        insights.sort(key=lambda item: item["significance_score"], reverse=True)
        return make_json_safe(insights)
