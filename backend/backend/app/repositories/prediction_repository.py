"""Repository for PredictionModel and PredictionResult persistence."""

from __future__ import annotations

from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.models.prediction import PredictionModel, PredictionResult
from app.repositories.base import BaseRepository


class PredictionRepository(BaseRepository[PredictionModel]):
    """Data access for trained ML models and inference records."""

    def __init__(self) -> None:
        super().__init__(PredictionModel)

    def create_model(
        self,
        db: Session,
        *,
        user_id: int,
        dataset_id: int,
        version_id: int | None,
        task_type: str,
        algorithm: str,
        model_name: str,
        target_column: str,
        feature_columns_json: list[str],
        date_column: str | None,
        artifact_path: str,
        metrics_json: dict[str, Any],
        comparison_results_json: list[dict[str, Any]],
        feature_importance_json: list[dict[str, Any]],
        performance_chart_json: dict[str, Any],
        limitations: str,
        is_recommended: bool = True,
    ) -> PredictionModel:
        model = PredictionModel(
            user_id=user_id,
            dataset_id=dataset_id,
            version_id=version_id,
            task_type=task_type,
            algorithm=algorithm,
            model_name=model_name,
            target_column=target_column,
            feature_columns_json=feature_columns_json,
            date_column=date_column,
            artifact_path=artifact_path,
            metrics_json=metrics_json,
            comparison_results_json=comparison_results_json,
            feature_importance_json=feature_importance_json,
            performance_chart_json=performance_chart_json,
            limitations=limitations,
            is_recommended=is_recommended,
            status="ready",
        )
        return self.save(db, model)

    def get_owned_model(
        self, db: Session, model_id: int, user_id: int
    ) -> PredictionModel:
        model = db.get(PredictionModel, model_id)
        if model is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Prediction model {model_id} not found.",
            )
        if model.user_id != user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to access this trained model.",
            )
        return model

    def list_for_user(
        self, db: Session, user_id: int, *, dataset_id: int | None = None
    ) -> list[PredictionModel]:
        stmt = select(PredictionModel).where(PredictionModel.user_id == user_id)
        if dataset_id is not None:
            stmt = stmt.where(PredictionModel.dataset_id == dataset_id)
        stmt = stmt.order_by(desc(PredictionModel.created_at), desc(PredictionModel.id))
        return list(db.execute(stmt).scalars().all())

    def record_prediction_result(
        self,
        db: Session,
        *,
        user_id: int,
        model_id: int,
        dataset_id: int | None,
        prediction_type: str,
        input_data_json: dict[str, Any],
        output_data_json: dict[str, Any],
        prediction_intervals_json: dict[str, Any],
        summary_text: str,
    ) -> PredictionResult:
        res = PredictionResult(
            user_id=user_id,
            model_id=model_id,
            dataset_id=dataset_id,
            prediction_type=prediction_type,
            input_data_json=input_data_json,
            output_data_json=output_data_json,
            prediction_intervals_json=prediction_intervals_json,
            summary_text=summary_text,
        )
        db.add(res)
        db.commit()
        db.refresh(res)
        return res
