"""Repository for AnalysisHistory, Visualization, and Insight persistence."""

from __future__ import annotations

from typing import Any

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.models.analysis import AnalysisHistory, Insight, Visualization
from app.repositories.base import BaseRepository


class AnalysisRepository(BaseRepository[AnalysisHistory]):
    """Data access for persisted analyses, insights, and saved visualizations."""

    def __init__(self) -> None:
        super().__init__(AnalysisHistory)

    def record_analysis(
        self,
        db: Session,
        *,
        user_id: int,
        dataset_id: int,
        version_id: int | None,
        analysis_type: str,
        title: str,
        parameters_json: dict[str, Any],
        result_json: dict[str, Any],
    ) -> AnalysisHistory:
        entry = AnalysisHistory(
            user_id=user_id,
            dataset_id=dataset_id,
            version_id=version_id,
            analysis_type=analysis_type,
            title=title,
            parameters_json=parameters_json,
            result_json=result_json,
        )
        return self.save(db, entry)

    def replace_insights_for_version(
        self,
        db: Session,
        *,
        user_id: int,
        dataset_id: int,
        version_id: int | None,
        insights_payload: list[dict[str, Any]],
    ) -> list[Insight]:
        if version_id is not None:
            existing = db.execute(
                select(Insight).where(
                    Insight.user_id == user_id,
                    Insight.dataset_id == dataset_id,
                    Insight.version_id == version_id,
                )
            ).scalars().all()
            for item in existing:
                db.delete(item)
            db.flush()

        created: list[Insight] = []
        for item in insights_payload:
            obj = Insight(
                user_id=user_id,
                dataset_id=dataset_id,
                version_id=version_id,
                title=item["title"],
                insight_type=item["insight_type"],
                description=item["description"],
                evidence_json=item["evidence"],
                methodology=item["methodology"],
                relevant_columns_json=item["relevant_columns"],
                recommended_visualization_json=item["recommended_visualization"],
                limitations=item.get("limitations", ""),
                significance_score=float(item.get("significance_score", 0.0)),
            )
            db.add(obj)
            created.append(obj)
        db.commit()
        for obj in created:
            db.refresh(obj)
        return created

    def save_visualization(
        self,
        db: Session,
        *,
        user_id: int,
        dataset_id: int,
        version_id: int | None,
        title: str,
        chart_type: str,
        x_axis: str | None,
        y_axis: str | None,
        aggregation: str | None,
        filters_json: dict[str, Any],
        plotly_figure_json: dict[str, Any],
        explanation: str,
        observations_json: list[str],
        is_recommended: bool = False,
    ) -> Visualization:
        viz = Visualization(
            user_id=user_id,
            dataset_id=dataset_id,
            version_id=version_id,
            title=title,
            chart_type=chart_type,
            x_axis=x_axis,
            y_axis=y_axis,
            aggregation=aggregation,
            filters_json=filters_json,
            plotly_figure_json=plotly_figure_json,
            explanation=explanation,
            observations_json=observations_json,
            is_recommended=is_recommended,
        )
        db.add(viz)
        db.commit()
        db.refresh(viz)
        return viz

    def list_visualizations_for_dataset(
        self, db: Session, user_id: int, dataset_id: int
    ) -> list[Visualization]:
        stmt = (
            select(Visualization)
            .where(Visualization.user_id == user_id, Visualization.dataset_id == dataset_id)
            .order_by(desc(Visualization.created_at), desc(Visualization.id))
        )
        return list(db.execute(stmt).scalars().all())
