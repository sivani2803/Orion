"""Automated executive summary generator backed by verified dataset analytics."""

from __future__ import annotations

from typing import Any

import pandas as pd

from app.models.dataset import Dataset, DatasetVersion
from app.services.anomaly_service import AnomalyService
from app.services.correlation_service import CorrelationService
from app.services.insight_service import InsightService
from app.services.statistics_service import StatisticsService
from app.services.trend_service import TrendService
from app.utils.dataframe_utils import make_json_safe


class SummaryService:
    """Synthesizes dataset profile, insights, risks, opportunities, and limitations."""

    def __init__(
        self,
        stats_service: StatisticsService | None = None,
        corr_service: CorrelationService | None = None,
        anomaly_service: AnomalyService | None = None,
        trend_service: TrendService | None = None,
        insight_service: InsightService | None = None,
    ) -> None:
        self.stats_service = stats_service or StatisticsService()
        self.corr_service = corr_service or CorrelationService()
        self.anomaly_service = anomaly_service or AnomalyService()
        self.trend_service = trend_service or TrendService()
        self.insight_service = insight_service or InsightService(
            self.stats_service, self.corr_service, self.anomaly_service, self.trend_service
        )

    def build_executive_summary(
        self,
        *,
        dataset: Dataset,
        version: DatasetVersion,
        df: pd.DataFrame,
        insights: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        profile = version.profile_json or {}
        quality = profile.get("quality_assessment", {})
        missing_summary = profile.get("missing_summary", {})
        dup_summary = profile.get("duplicate_records", {})
        type_summary = profile.get("column_type_summary", {})

        stats_data = self.stats_service.analyze(df)
        corr_data = self.corr_service.analyze(df)
        anomaly_data = self.anomaly_service.detect(df)
        trend_data = self.trend_service.analyze(df)
        discovered = insights or self.insight_service.discover_insights(
            df,
            stats_result=stats_data,
            corr_result=corr_data,
            anomaly_result=anomaly_data,
            trend_result=trend_data,
        )

        # Statistical observations
        stat_obs: list[str] = []
        for col, cstat in list(stats_data.get("numerical_statistics", {}).items())[:4]:
            stat_obs.append(
                f"'{col}' spans {cstat.get('min')} to {cstat.get('max')} "
                f"(mean={cstat.get('mean')}, median={cstat.get('median')}, std={cstat.get('std')})."
            )
        for test in stats_data.get("statistical_tests", []):
            if test.get("assumptions_met") and test.get("significant"):
                stat_obs.append(test["interpretation"])
        if not stat_obs:
            stat_obs.append("Dataset primarily comprises categorical or identifier fields without continuous metrics.")

        # Risks & Opportunities
        risks: list[str] = []
        opportunities: list[str] = []
        recommendations: list[str] = []

        missing_pct = float(missing_summary.get("missing_cell_percentage", 0.0))
        if missing_pct > 0:
            risks.append(
                f"Missing data affects {missing_pct}% of cells across "
                f"{len(missing_summary.get('columns_with_missing', []))} column(s), which may bias uncleaned summaries."
            )
            recommendations.append(
                "Run ORION's recommended missing-value imputation or row filtering pipeline prior to predictive modeling."
            )

        dup_rows = int(dup_summary.get("duplicate_rows", 0))
        if dup_rows > 0:
            risks.append(f"{dup_rows} exact duplicate record(s) may inflate totals and distort frequency counts.")
            recommendations.append("Deduplicate records and verify upstream ingestion keys.")

        mv_anom = anomaly_data.get("multivariate_anomalies", {})
        if mv_anom.get("applied") and mv_anom.get("anomaly_count", 0) > 0:
            risks.append(
                f"{mv_anom['anomaly_count']} multivariate outlier record(s) ({mv_anom['anomaly_percentage']}%) "
                "could skew linear models or summary averages."
            )

        for trend in trend_data.get("trends", []):
            if trend["direction"] == "decreasing":
                risks.append(
                    f"Downward trajectory observed in '{trend['metric_column']}' "
                    f"(slope={trend['slope']}/period)."
                )
            elif trend["direction"] == "increasing":
                opportunities.append(
                    f"Positive momentum in '{trend['metric_column']}' "
                    f"(overall change={trend.get('overall_change_pct')}%)."
                )

        for ins in discovered:
            if ins["insight_type"] == "category_performance":
                top_cat = ins["evidence"].get("top_category", {})
                opportunities.append(
                    f"High concentration in leading segment '{top_cat.get('category')}' "
                    f"(contributing {ins['evidence'].get('top_share_pct')}% among top groups)."
                )

        strong_corrs = [
            p for p in corr_data.get("top_relationships", [])
            if abs(p.get("pearson_r") or 0.0) >= 0.5
        ]
        if strong_corrs:
            top_pair = strong_corrs[0]
            opportunities.append(
                f"Strong statistical association between '{top_pair['column_a']}' and '{top_pair['column_b']}' "
                f"(r={top_pair['pearson_r']}) provides predictive modeling signal."
            )

        if len(df) >= 30 and len(type_summary.get("numerical", [])) >= 2:
            recommendations.append(
                "Dataset size and feature diversity support training regression, classification, or forecasting models."
            )
        if not risks:
            risks.append("No major structural quality or downward trend risks were flagged in this version.")
        if not opportunities:
            opportunities.append("Explore segment-level breakdowns and time-window comparisons to uncover hidden drivers.")
        if not recommendations:
            recommendations.append("Generate interactive visualizations and stakeholder stories to validate domain context.")

        limitations = list(
            dict.fromkeys(
                stats_data.get("limitations", [])
                + anomaly_data.get("limitations", [])
                + trend_data.get("limitations", [])
                + [corr_data.get("causation_disclaimer", "")]
            )
        )
        limitations = [lim for lim in limitations if lim]

        condition_status = "Analysis-ready" if version.quality_score >= 85 else (
            "Usable with targeted cleaning" if version.quality_score >= 65 else "Requires cleaning before modeling"
        )

        return make_json_safe(
            {
                "dataset_id": dataset.id,
                "dataset_name": dataset.name,
                "version_id": version.id,
                "version_number": version.version_number,
                "dataset_condition": {
                    "status": condition_status,
                    "rows": int(df.shape[0]),
                    "columns": int(df.shape[1]),
                    "is_original_version": version.is_original,
                    "column_types": {k: len(v) for k, v in type_summary.items()},
                },
                "data_quality_findings": quality,
                "most_meaningful_discoveries": discovered[:6],
                "important_statistical_observations": stat_obs[:6],
                "potential_risks": risks[:6],
                "relevant_opportunities": opportunities[:6],
                "practical_recommendations": recommendations[:6],
                "limitations": limitations,
            }
        )
