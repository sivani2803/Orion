"""ORION Storytelling Engine: turns verified analytics into style-adapted coherent stories."""

from __future__ import annotations

import json
from typing import Any

import pandas as pd
from pydantic import BaseModel
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.models.dataset import Dataset, DatasetVersion
from app.models.prediction import PredictionModel
from app.schemas.storytelling import DetailLevel, NarrativeStyle, StorySection
from app.services.anomaly_service import AnomalyService
from app.services.correlation_service import CorrelationService
from app.services.groq_service import GroqService
from app.services.insight_service import InsightService
from app.services.statistics_service import StatisticsService
from app.services.summary_service import SummaryService
from app.services.trend_service import TrendService
from app.utils.dataframe_utils import make_json_safe


class _GroqStorySections(BaseModel):
    executive_summary: str
    dataset_overview: str
    key_patterns: str
    trends: str
    variable_relationships: str
    anomalies: str
    predictive_insights: str
    final_conclusion: str


class StorytellingService:
    """Transforms verified statistical, trend, anomaly, and ML findings into coherent narratives."""

    STYLE_GUIDANCE: dict[NarrativeStyle, str] = {
        "business_executive": "Concise, decision-oriented executive briefing focusing on KPIs, risks, drivers, and ROI impact.",
        "academic_researcher": "Formal, methodologically precise prose noting test assumptions, p-values, effect directions, and empirical limitations.",
        "student_friendly": "Clear, encouraging, jargon-explained educational tone connecting statistical metrics to everyday intuition.",
        "technical_analyst": "Detailed analytical breakdown emphasizing distributions, variance, correlations, model diagnostics, and edge cases.",
        "general_audience": "Accessible, engaging plain-English storytelling that highlights big-picture patterns without dense math jargon.",
    }

    def __init__(self, groq_service: GroqService | None = None) -> None:
        self.groq_service = groq_service or GroqService()
        self.stats_service = StatisticsService()
        self.corr_service = CorrelationService()
        self.anomaly_service = AnomalyService()
        self.trend_service = TrendService()
        self.insight_service = InsightService(
            self.stats_service, self.corr_service, self.anomaly_service, self.trend_service
        )
        self.summary_service = SummaryService(
            self.stats_service, self.corr_service, self.anomaly_service, self.trend_service, self.insight_service
        )

    def generate_story(
        self,
        db: Session,
        *,
        dataset: Dataset,
        version: DatasetVersion,
        df: pd.DataFrame,
        narrative_style: NarrativeStyle = "business_executive",
        detail_level: DetailLevel = "standard",
        focus_topic: str | None = None,
    ) -> dict[str, Any]:
        stats_data = self.stats_service.analyze(df)
        corr_data = self.corr_service.analyze(df)
        anomaly_data = self.anomaly_service.detect(df)
        trend_data = self.trend_service.analyze(df)
        insights = self.insight_service.discover_insights(
            df,
            stats_result=stats_data,
            corr_result=corr_data,
            anomaly_result=anomaly_data,
            trend_result=trend_data,
        )
        exec_summary = self.summary_service.build_executive_summary(
            dataset=dataset, version=version, df=df, insights=insights
        )

        # Pull latest trained predictive model for this dataset if available
        latest_model = db.execute(
            select(PredictionModel)
            .where(PredictionModel.dataset_id == dataset.id, PredictionModel.user_id == dataset.user_id)
            .order_by(desc(PredictionModel.created_at))
            .limit(1)
        ).scalar_one_or_none()

        baseline = self._build_deterministic_story(
            dataset=dataset,
            version=version,
            exec_summary=exec_summary,
            stats_data=stats_data,
            corr_data=corr_data,
            anomaly_data=anomaly_data,
            trend_data=trend_data,
            insights=insights,
            latest_model=latest_model,
            style=narrative_style,
            detail_level=detail_level,
            focus_topic=focus_topic,
        )

        used_ai = False
        model_name = "orion-story-engine"

        if self.groq_service.is_configured:
            sys_prompt = (
                "You are ORION, an AI data storytelling engine. Rewrite and weave the provided verified "
                "analytical facts into a cohesive story matching the requested narrative_style and detail_level. "
                f"Style guidance: {self.STYLE_GUIDANCE[narrative_style]} "
                "STRICT RULES: Only state numbers, columns, and metrics present in verified_facts. "
                "Do not invent metrics or confidence scores. Explicitly separate observations from interpretations, "
                "predictions, and recommendations. Never claim correlation equals causation."
            )
            verified_facts = {
                "dataset_name": dataset.name,
                "version_number": version.version_number,
                "narrative_style": narrative_style,
                "detail_level": detail_level,
                "focus_topic": focus_topic,
                "baseline_facts": {
                    "overview": baseline["dataset_overview"],
                    "discoveries": baseline["important_discoveries"],
                    "patterns": baseline["key_patterns"],
                    "trends": baseline["trends"],
                    "relationships": baseline["variable_relationships"],
                    "anomalies": baseline["anomalies"],
                    "predictive_insights": baseline["predictive_insights"],
                    "recommendations": baseline["practical_recommendations"],
                    "limitations": baseline["analytical_limitations"],
                },
            }
            enhanced, used_model = self.groq_service.generate_structured_json(
                system_prompt=sys_prompt,
                user_prompt=json.dumps(verified_facts, default=str),
                response_model=_GroqStorySections,
                temperature=0.3,
            )
            if enhanced is not None:
                used_ai = True
                model_name = used_model
                baseline["executive_summary"] = enhanced.executive_summary
                baseline["dataset_overview"] = enhanced.dataset_overview
                baseline["key_patterns"] = enhanced.key_patterns
                baseline["trends"] = enhanced.trends
                baseline["variable_relationships"] = enhanced.variable_relationships
                baseline["anomalies"] = enhanced.anomalies
                baseline["predictive_insights"] = enhanced.predictive_insights
                baseline["final_conclusion"] = enhanced.final_conclusion

        sections = self._assemble_sections(baseline)
        full_narrative = self._assemble_full_narrative(baseline, sections)

        return make_json_safe(
            {
                "dataset_id": dataset.id,
                "dataset_name": dataset.name,
                "version_id": version.id,
                "version_number": version.version_number,
                "narrative_style": narrative_style,
                "detail_level": detail_level,
                "used_ai_enhancement": used_ai,
                "model_name": model_name,
                "title": baseline["title"],
                "executive_summary": baseline["executive_summary"],
                "dataset_overview": baseline["dataset_overview"],
                "important_discoveries": baseline["important_discoveries"],
                "supporting_evidence": baseline["supporting_evidence"],
                "key_patterns": baseline["key_patterns"],
                "trends": baseline["trends"],
                "variable_relationships": baseline["variable_relationships"],
                "anomalies": baseline["anomalies"],
                "predictive_insights": baseline["predictive_insights"],
                "practical_recommendations": baseline["practical_recommendations"],
                "analytical_limitations": baseline["analytical_limitations"],
                "final_conclusion": baseline["final_conclusion"],
                "sections": [s.model_dump() for s in sections],
                "full_narrative": full_narrative,
            }
        )

    def _build_deterministic_story(
        self,
        *,
        dataset: Dataset,
        version: DatasetVersion,
        exec_summary: dict[str, Any],
        stats_data: dict[str, Any],
        corr_data: dict[str, Any],
        anomaly_data: dict[str, Any],
        trend_data: dict[str, Any],
        insights: list[dict[str, Any]],
        latest_model: PredictionModel | None,
        style: NarrativeStyle,
        detail_level: DetailLevel,
        focus_topic: str | None,
    ) -> dict[str, Any]:
        profile = version.profile_json or {}
        dims = profile.get("dimensions", {"rows": version.row_count, "columns": version.column_count})
        qa = profile.get("quality_assessment", {})
        types = profile.get("column_type_summary", {})
        num_cols = types.get("numerical", [])
        cat_cols = types.get("categorical", [])
        dt_cols = types.get("datetime", [])

        style_prefix = {
            "business_executive": "Executive Intelligence Briefing",
            "academic_researcher": "Empirical Analytical Monograph",
            "student_friendly": "Guided Data Exploration Story",
            "technical_analyst": "Technical Diagnostic & Pattern Report",
            "general_audience": "Data Story & Key Takeaways",
        }[style]
        title = f"ORION {style_prefix}: {dataset.name}" + (f" ({focus_topic})" if focus_topic else "")

        max_items = 2 if detail_level == "brief" else (4 if detail_level == "standard" else 7)

        # Dataset overview (Observation)
        dataset_overview = (
            f"[Observation] Dataset '{dataset.name}' (version {version.version_number}) comprises "
            f"{dims.get('rows', version.row_count):,} records across {dims.get('columns', version.column_count)} columns "
            f"({len(num_cols)} numerical, {len(cat_cols)} categorical, {len(dt_cols)} datetime). "
            f"Data quality scored {qa.get('overall_score', version.quality_score)}/100 (Grade {qa.get('grade', 'N/A')}). "
            f"{qa.get('explanation', '')}"
        )

        # Discoveries & Evidence
        top_insights = insights[:max_items]
        important_discoveries = [
            f"{ins['title']}: {ins['description']}" for ins in top_insights
        ] or ["No strong statistical anomalies, trends, or correlations exceeded thresholds in this version."]

        supporting_evidence = [
            {
                "discovery": ins["title"],
                "type": ins["insight_type"],
                "methodology": ins["methodology"],
                "relevant_columns": ins["relevant_columns"],
                "metrics": ins["evidence"],
            }
            for ins in top_insights
        ]

        # Key patterns (group performance & distributions)
        grouped = stats_data.get("grouped_aggregations", [])
        pattern_parts: list[str] = []
        for g in grouped[: (1 if detail_level == "brief" else 3)]:
            groups = g.get("groups", [])
            if len(groups) >= 2:
                pattern_parts.append(
                    f"[Observation] Across '{g['group_by']}', '{groups[0]['category']}' leads in total "
                    f"'{g['metric']}' ({groups[0]['sum']}, mean={groups[0]['mean']}), while '{groups[-1]['category']}' "
                    f"records the lowest ({groups[-1]['sum']}, mean={groups[-1]['mean']})."
                )
        sig_tests = [t for t in stats_data.get("statistical_tests", []) if t.get("assumptions_met") and t.get("significant")]
        for t in sig_tests[:2]:
            pattern_parts.append(f"[Interpretation] {t['interpretation']}")
        if not pattern_parts:
            pattern_parts.append(
                "[Observation] Distributional patterns across available columns show balanced or single-group structure without sharp segment divergence."
            )
        key_patterns = " ".join(pattern_parts)

        # Trends
        trends_list = trend_data.get("trends", [])
        if trends_list:
            trend_sentences = [f"[Observation] {t['interpretation']}" for t in trends_list[:max_items]]
            for t in trends_list[:2]:
                if t.get("seasonality", {}).get("detected"):
                    trend_sentences.append(f"[Interpretation] {t['seasonality']['interpretation']}")
            trends_text = " ".join(trend_sentences)
        else:
            trends_text = (
                "[Observation] " + trend_data.get("summary", "Temporal trend analysis was not applicable to this schema.")
            )

        # Variable relationships
        top_corrs = corr_data.get("top_relationships", [])
        if top_corrs:
            corr_lines = [f"[Observation] {c['interpretation']}" for c in top_corrs[: (1 if detail_level == "brief" else 3)]]
            corr_lines.append(f"[Limitation] {corr_data['causation_disclaimer']}")
            relationships_text = " ".join(corr_lines)
        else:
            relationships_text = "[Observation] Insufficient non-constant numerical pairs to measure pairwise correlation."

        # Anomalies
        mv_anom = anomaly_data.get("multivariate_anomalies", {})
        anom_parts = [f"[Observation] {anomaly_data.get('summary', '')}"]
        if mv_anom.get("applied") and mv_anom.get("anomaly_count", 0) > 0:
            anom_parts.append(
                f"[Interpretation] Isolation Forest flagged {mv_anom['anomaly_count']} multi-feature records "
                f"({mv_anom['anomaly_percentage']}%), warranting domain verification before modeling or executive reporting."
            )
        anomalies_text = " ".join(anom_parts)

        # Predictive insights
        if latest_model is not None:
            metrics = latest_model.metrics_json or {}
            predictive_insights = (
                f"[Prediction] A trained {latest_model.algorithm} ({latest_model.task_type}) model predicting "
                f"'{latest_model.target_column}' is persisted (metrics: {json.dumps(metrics)}). "
                f"Limitation: {latest_model.limitations}"
            )
        elif int(dims.get("rows", version.row_count)) >= 30 and len(num_cols) >= 2:
            lead_corr = top_corrs[0] if top_corrs else None
            predictive_insights = (
                "[Prediction] Predictive modeling has not been executed yet on this dataset, "
                "but sample size and feature relationships"
                + (
                    f" (such as '{lead_corr['column_a']}' vs. '{lead_corr['column_b']}', r={lead_corr['pearson_r']})"
                    if lead_corr
                    else ""
                )
                + " make it suitable for ORION's regression, classification, or forecasting pipeline."
            )
        else:
            predictive_insights = (
                "[Prediction] Dataset currently has limited records or numerical predictors for supervised machine learning; "
                "interpret observed patterns descriptively until additional records are gathered."
            )

        # Executive summary
        lead_discovery = important_discoveries[0]
        exec_summary_text = (
            f"[Synthesis] {dataset.name} (v{version.version_number}, {dims.get('rows', 0):,} rows) "
            f"achieved a quality score of {qa.get('overall_score', version.quality_score)}/100. "
            f"Headline finding: {lead_discovery} "
            + (f"Focus context: {focus_topic}. " if focus_topic else "")
            + (
                "Key priority for stakeholders is reviewing the top-performing segments, validating flagged anomalies, "
                "and acting on verified drivers without assuming causation."
            )
        )
        if style == "student_friendly":
            exec_summary_text += (
                " Think of this summary as a map connecting the main averages, trends, and outliers "
                "so you can see what stands out right away."
            )

        recommendations = exec_summary.get("practical_recommendations", [])[:max_items]
        limitations = exec_summary.get("limitations", [])[:max_items]

        final_conclusion = (
            f"[Synthesis] Connecting the dots across '{dataset.name}' reveals concrete quantitative structure: "
            f"{len(insights)} evidence-backed insight(s) were verified directly from the underlying records. "
            f"Next recommended step: {recommendations[0] if recommendations else 'explore targeted visualizations and predictive modeling.'}"
        )

        return {
            "title": title,
            "executive_summary": exec_summary_text,
            "dataset_overview": dataset_overview,
            "important_discoveries": important_discoveries,
            "supporting_evidence": supporting_evidence,
            "key_patterns": key_patterns,
            "trends": trends_text,
            "variable_relationships": relationships_text,
            "anomalies": anomalies_text,
            "predictive_insights": predictive_insights,
            "practical_recommendations": recommendations,
            "analytical_limitations": limitations,
            "final_conclusion": final_conclusion,
        }

    def _assemble_sections(self, b: dict[str, Any]) -> list[StorySection]:
        return [
            StorySection(heading="Executive Summary", epistemic_label="synthesis", content=b["executive_summary"]),
            StorySection(heading="Dataset Overview", epistemic_label="observation", content=b["dataset_overview"]),
            StorySection(
                heading="Important Discoveries",
                epistemic_label="observation",
                content="\n".join(f"- {d}" for d in b["important_discoveries"]),
                supporting_metrics={"count": len(b["important_discoveries"])},
            ),
            StorySection(heading="Key Patterns", epistemic_label="interpretation", content=b["key_patterns"]),
            StorySection(heading="Trends & Seasonality", epistemic_label="observation", content=b["trends"]),
            StorySection(heading="Variable Relationships", epistemic_label="interpretation", content=b["variable_relationships"]),
            StorySection(heading="Anomalies & Unusual Observations", epistemic_label="observation", content=b["anomalies"]),
            StorySection(heading="Predictive Insights", epistemic_label="prediction", content=b["predictive_insights"]),
            StorySection(
                heading="Practical Recommendations",
                epistemic_label="recommendation",
                content="\n".join(f"- {r}" for r in b["practical_recommendations"]),
            ),
            StorySection(
                heading="Analytical Limitations",
                epistemic_label="limitation",
                content="\n".join(f"- {l}" for l in b["analytical_limitations"]),
            ),
            StorySection(heading="Conclusion", epistemic_label="synthesis", content=b["final_conclusion"]),
        ]

    def _assemble_full_narrative(self, b: dict[str, Any], sections: list[StorySection]) -> str:
        parts = [f"# {b['title']}\n"]
        for sec in sections:
            parts.append(f"## {sec.heading}\n{sec.content}\n")
        return "\n".join(parts).strip()
