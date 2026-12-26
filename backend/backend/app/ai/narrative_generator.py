"""Grounded natural-language narrative generation for assistant responses."""

from __future__ import annotations

import json
from typing import Any

from app.schemas.assistant import QueryPlan
from app.services.groq_service import GroqService


class NarrativeGenerator:
    """Translates verified analytical execution results into clear human explanations."""

    def __init__(self, groq_service: GroqService | None = None) -> None:
        self.groq_service = groq_service or GroqService()

    def generate_answer(
        self,
        *,
        question: str,
        plan: QueryPlan,
        computed_result: dict[str, Any],
        use_groq: bool = True,
    ) -> tuple[str, bool, str]:
        """Return (narrative, used_fallback, model_name)."""
        if use_groq and self.groq_service.is_configured:
            sys_prompt = (
                "You are ORION, an AI data storytelling and analytical intelligence assistant. "
                "Explain the computed analytical results accurately in clear, concise prose. "
                "CRITICAL RULES: "
                "1) Cite ONLY numbers, categories, and columns present in computed_result. "
                "2) Never invent or extrapolate figures not present in computed_result. "
                "3) Never claim correlation implies causation. "
                "4) Mention relevant caveats or sample limitations briefly when present."
            )
            user_prompt = json.dumps(
                {
                    "user_question": question,
                    "intent": plan.intent,
                    "execution_plan": plan.model_dump(),
                    "computed_result": computed_result,
                },
                default=str,
            )
            text, model_used = self.groq_service.generate_text(
                system_prompt=sys_prompt,
                user_prompt=user_prompt,
                temperature=0.2,
                max_tokens=700,
            )
            if text:
                return text, False, model_used

        return self._local_narrative(plan, computed_result), True, "local-narrative-engine"

    def _local_narrative(self, plan: QueryPlan, res: dict[str, Any]) -> str:
        op = res.get("operation", plan.operation)
        if res.get("row_count") == 0 and "message" in res:
            return res["message"]

        if op == "summary":
            dims = res.get("dimensions", {})
            qa = res.get("quality_assessment", {})
            highlights = res.get("numerical_highlights", {})
            parts = [
                f"Dataset overview: {dims.get('rows', 0)} rows across {dims.get('columns', 0)} columns, "
                f"with an overall quality score of {qa.get('overall_score', 'N/A')}/100 (Grade {qa.get('grade', 'N/A')})."
            ]
            if highlights:
                col_list = [
                    f"{col} (mean={vals.get('mean')}, median={vals.get('median')})"
                    for col, vals in list(highlights.items())[:3]
                ]
                parts.append("Key numerical metrics include: " + "; ".join(col_list) + ".")
            return " ".join(parts)

        if op == "anomaly":
            return res.get("summary", "Anomaly analysis completed.")

        if op == "correlation":
            pairs = res.get("top_relationships", [])
            if not pairs:
                return "No statistically computable numerical correlation pairs were found in the dataset."
            top = pairs[0]
            return (
                f"The strongest linear relationship is between '{top['column_a']}' and '{top['column_b']}' "
                f"(Pearson r={top['pearson_r']}, Spearman rho={top['spearman_rho']}, classified as {top['strength']} {top['direction']}). "
                f"{res.get('causation_disclaimer', '')}"
            )

        if op == "trend":
            trends = res.get("trends", [])
            if not trends:
                return res.get("summary", "Insufficient temporal records to determine trend.")
            return " ".join(t["interpretation"] for t in trends[:2])

        if op == "forecast":
            forecasts = res.get("forecasts", [])
            if not forecasts:
                return res.get("message", "Forecast could not be generated.")
            first_f = forecasts[0]
            return (
                f"Based on {res.get('historical_periods')} historical periods of '{res.get('target_column')}' "
                f"(last observed {res.get('last_observed_period')}: {res.get('last_observed_value')}), "
                f"the projected value for {first_f['period']} is {first_f['predicted_value']} "
                f"(95% interval: {first_f['lower_95']} to {first_f['upper_95']}). "
                f"Note: {res.get('limitations', '')}"
            )

        if op == "compare":
            if "difference" in res and res["difference"]:
                d = res["difference"]
                return (
                    f"Comparing {res['metric']} from {d['from_period']} to {d['to_period']}: "
                    f"absolute change is {d['absolute_difference']} ({d.get('percentage_change')}%)."
                )
            groups = res.get("groups", [])
            if groups:
                top = groups[0]
                return (
                    f"Comparing {res['metric']} across {res['dimension']}: "
                    f"'{top[res['dimension']]}' leads with total {top['sum']:.2f} (mean={top['mean']:.2f})."
                )
            return res.get("message", "Comparison completed.")

        if "grouped_results" in res and res["grouped_results"]:
            rows = res["grouped_results"]
            top = rows[0]
            grp_col = res["group_by"]
            target = res.get("target_column") or "records"
            qualifier = "lowest" if plan.sort_order == "asc" else "highest"
            top_summary = (
                f"'{top[grp_col]}' has the {qualifier} {op} of {target} at {top['value']}"
            )
            if len(rows) > 1:
                runner = rows[1]
                top_summary += f", followed by '{runner[grp_col]}' ({runner['value']})."
            else:
                top_summary += "."
            return top_summary

        if "records" in res and res["records"]:
            return (
                f"Returned top {len(res['records'])} record(s) ordered by '{res.get('target_column')}' "
                f"({res.get('sort_order')})."
            )

        if "value" in res and res["value"] is not None:
            return (
                f"Across {res.get('count')} valid observations, the {op} of '{res.get('target_column')}' "
                f"is {res['value']} (mean={res.get('mean')}, median={res.get('median')})."
            )

        if "row_count" in res:
            return f"Found {res['row_count']} matching record(s)."

        return "Analysis completed based on the selected dataset version."
