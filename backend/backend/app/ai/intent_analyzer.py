"""Natural-language intent classification and column entity matching."""

from __future__ import annotations

import re
from typing import Any


class IntentAnalyzer:
    """Identifies analytical intent and extracts candidate column references from questions."""

    INTENT_KEYWORDS: list[tuple[str, tuple[str, ...]]] = [
        ("anomaly_detection", ("anomal", "outlier", "unusual", "spike", "weird", "suspicious", "extreme")),
        ("prediction_forecast", ("predict", "forecast", "next month", "next quarter", "next year", "future", "projection")),
        ("correlation", ("correlat", "relationship", "associat", "factor", "driver", "linked", "heatmap", "declin")),
        ("trend_analysis", ("trend", "over time", "growth", "trajectory", "seasonal", "monthly", "yearly", "daily")),
        ("comparison", ("compare", "versus", "vs", "between", "difference", "higher than", "lower than")),
        ("dataset_summary", ("summarize", "summary", "overview", "describe", "profile", "about this dataset", "quality")),
        ("chart_explanation", ("explain this", "explain chart", "explain correlation", "what does this chart")),
        ("ranking", ("highest", "lowest", "top ", "bottom ", "most ", "least ", "best ", "worst ", "largest", "smallest", "rank")),
        ("filtering", ("where ", "only ", "filter ", "how many", "count ")),
        ("aggregation", ("average", "mean", "median", "sum", "total", "min", "max", "minimum", "maximum")),
    ]

    def classify_intent(self, question: str) -> str:
        lowered = question.lower()
        for intent, keywords in self.INTENT_KEYWORDS:
            if any(kw in lowered for kw in keywords):
                return intent
        return "aggregation"

    def match_columns(
        self,
        question: str,
        columns_meta: list[dict[str, Any]],
    ) -> dict[str, list[str]]:
        """Match column names mentioned explicitly or via token overlap in the question."""
        lowered = question.lower()
        tokens = set(re.findall(r"[a-z0-9_]+", lowered))

        matched_numerical: list[str] = []
        matched_categorical: list[str] = []
        matched_datetime: list[str] = []

        for meta in columns_meta:
            col = meta["column_name"]
            sem = meta["semantic_type"]
            col_lower = col.lower()
            col_tokens = set(re.findall(r"[a-z0-9_]+", col_lower))

            # Direct substring match or token match (e.g., "sales" matches "total_sales" or "sales_amount")
            is_match = (
                re.search(rf"\b{re.escape(col_lower)}\b", lowered) is not None
                or col_lower.replace("_", " ") in lowered
                or bool(col_tokens & tokens - {"id", "the", "and", "for", "with", "of", "in", "by"})
            )
            if not is_match:
                continue

            if sem == "numerical" and not meta.get("is_identifier"):
                matched_numerical.append(col)
            elif sem in ("categorical", "boolean") and not meta.get("is_identifier"):
                matched_categorical.append(col)
            elif sem == "datetime":
                matched_datetime.append(col)

        return {
            "numerical": matched_numerical,
            "categorical": matched_categorical,
            "datetime": matched_datetime,
        }
