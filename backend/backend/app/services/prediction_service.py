"""Predictive intelligence service orchestrating training, evaluation, inference, and forecasting."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.ml.classification import train_and_compare_classifiers
from app.ml.forecasting import run_time_series_forecast
from app.ml.model_registry import ModelRegistry
from app.ml.preprocessing import infer_ml_task, select_features_and_validate
from app.ml.regression import train_and_compare_regressors
from app.models.user import User
from app.repositories.prediction_repository import PredictionRepository
from app.schemas.prediction import (
    ForecastRequest,
    ForecastResponse,
    PredictRequest,
    PredictResponse,
    PredictionModelResponse,
    TrainModelRequest,
)
from app.services.dataset_service import DatasetService
from app.utils.dataframe_utils import make_json_safe


class PredictionService:
    """Manages ML training, model comparison, persisted artifacts, inference, and forecasting."""

    def __init__(
        self,
        dataset_service: DatasetService | None = None,
        pred_repo: PredictionRepository | None = None,
        registry: ModelRegistry | None = None,
    ) -> None:
        self.dataset_service = dataset_service or DatasetService()
        self.pred_repo = pred_repo or PredictionRepository()
        self.registry = registry or ModelRegistry()

    def train_model(
        self, db: Session, user: User, payload: TrainModelRequest
    ) -> PredictionModelResponse:
        dataset, version, df = self.dataset_service.load_version_dataframe(
            db, user, payload.dataset_id, version_id=payload.version_id
        )
        task_type = infer_ml_task(df, payload.target_column, payload.task_type)
        X, y, num_feats, cat_feats, excluded = select_features_and_validate(
            df,
            target_column=payload.target_column,
            task_type=task_type,
            feature_columns=payload.feature_columns,
        )

        # Preserve raw original columns expected at inference time (e.g., convert __year back to original date col)
        raw_input_columns = self._extract_raw_feature_names(num_feats + cat_feats)

        if task_type == "regression":
            res = train_and_compare_regressors(
                X,
                y,
                numeric_features=num_feats,
                categorical_features=cat_feats,
                target_column=payload.target_column,
                test_size=payload.test_size,
                preferred_algorithm=payload.algorithm,
            )
            limitations = (
                f"Trained on {res['train_rows']} rows and evaluated on {res['test_rows']} holdout rows "
                f"(test R²={res['best_metrics']['r2_score']}, RMSE={res['best_metrics']['rmse']}). "
                "Predictions assume future records share the training feature distribution; "
                "prediction intervals reflect empirical holdout residual spread under homoscedastic assumptions. "
                "Feature importances indicate predictive signal rather than causal effects."
            )
        else:
            res = train_and_compare_classifiers(
                X,
                y,
                numeric_features=num_feats,
                categorical_features=cat_feats,
                target_column=payload.target_column,
                test_size=payload.test_size,
                preferred_algorithm=payload.algorithm,
            )
            limitations = (
                f"Trained on {res['train_rows']} rows and evaluated on {res['test_rows']} stratified holdout rows "
                f"(test accuracy={res['best_metrics']['accuracy']}, weighted F1={res['best_metrics']['f1_score']}). "
                "Performance can degrade under class imbalance or covariate shift; predicted probabilities "
                "reflect model confidence rather than calibrated causal certainty."
            )

        if excluded:
            limitations += f" Excluded {len(excluded)} identifier/unsupported column(s): {', '.join(excluded[:5])}."

        artifact_payload = {
            "task_type": task_type,
            "algorithm": res["best_algorithm"],
            "pipeline": res["best_pipeline"],
            "target_column": payload.target_column,
            "model_features": num_feats + cat_feats,
            "raw_input_columns": raw_input_columns,
            "numeric_features": num_feats,
            "categorical_features": cat_feats,
            "metrics": res["best_metrics"],
        }
        artifact_path = self.registry.save_artifact(
            user_id=user.id,
            dataset_id=dataset.id,
            task_type=task_type,
            algorithm=res["best_algorithm"],
            payload=artifact_payload,
        )

        model_name = (
            payload.model_name.strip()
            if payload.model_name
            else f"{res['best_display_name']} — {payload.target_column}"
        )

        saved = self.pred_repo.create_model(
            db,
            user_id=user.id,
            dataset_id=dataset.id,
            version_id=version.id,
            task_type=task_type,
            algorithm=res["best_algorithm"],
            model_name=model_name,
            target_column=payload.target_column,
            feature_columns_json=raw_input_columns,
            date_column=None,
            artifact_path=str(artifact_path),
            metrics_json=res["best_metrics"],
            comparison_results_json=res["comparison_results"],
            feature_importance_json=res["feature_importance"],
            performance_chart_json=res["performance_chart"],
            limitations=limitations,
            is_recommended=True,
        )
        return PredictionModelResponse.model_validate(saved)

    def predict(
        self, db: Session, user: User, payload: PredictRequest
    ) -> PredictResponse:
        model_record = self.pred_repo.get_owned_model(db, payload.model_id, user.id)
        if model_record.task_type == "forecasting":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This is a time-series forecasting model; use /api/v1/predictions/forecast instead.",
            )

        artifact = self.registry.load_artifact(
            user_id=user.id, artifact_path=model_record.artifact_path
        )
        pipe = artifact["pipeline"]
        model_features: list[str] = artifact["model_features"]
        numeric_features: set[str] = set(artifact.get("numeric_features", []))

        input_df = pd.DataFrame(payload.records)
        # Reconstruct derived date features if present in model_features
        prepared = pd.DataFrame(index=input_df.index)
        for feat in model_features:
            if "__" in feat and feat.rsplit("__", 1)[1] in ("year", "month", "dayofweek"):
                orig_col, part = feat.rsplit("__", 1)
                if orig_col in input_df.columns:
                    dt = pd.to_datetime(input_df[orig_col], errors="coerce")
                    prepared[feat] = getattr(dt.dt, part)
                else:
                    prepared[feat] = np.nan
            elif feat in input_df.columns:
                if feat in numeric_features:
                    prepared[feat] = pd.to_numeric(input_df[feat], errors="coerce")
                else:
                    prepared[feat] = input_df[feat]
            else:
                prepared[feat] = np.nan

        preds = pipe.predict(prepared)
        outputs: list[dict[str, Any]] = []
        intervals_summary: dict[str, Any] = {}

        if model_record.task_type == "regression":
            res_std = float(artifact.get("metrics", {}).get("residual_std") or artifact.get("metrics", {}).get("rmse") or 0.0)
            margin = 1.96 * res_std
            intervals_summary = {"level": 0.95, "half_width": round(margin, 4)}
            for idx, pred_val in enumerate(preds):
                p_float = float(pred_val)
                outputs.append(
                    {
                        "record_index": idx,
                        "predicted_value": round(p_float, 4),
                        "prediction_interval_95": (
                            {
                                "lower": round(p_float - margin, 4),
                                "upper": round(p_float + margin, 4),
                            }
                            if res_std > 0
                            else None
                        ),
                    }
                )
        else:
            proba_matrix = pipe.predict_proba(prepared) if hasattr(pipe, "predict_proba") else None
            classes = list(pipe.classes_) if hasattr(pipe, "classes_") else []
            for idx, pred_label in enumerate(preds):
                entry: dict[str, Any] = {
                    "record_index": idx,
                    "predicted_class": str(pred_label),
                }
                if proba_matrix is not None and classes:
                    probs = {str(c): round(float(p), 4) for c, p in zip(classes, proba_matrix[idx])}
                    entry["class_probabilities"] = probs
                outputs.append(entry)

        saved_res = self.pred_repo.record_prediction_result(
            db,
            user_id=user.id,
            model_id=model_record.id,
            dataset_id=model_record.dataset_id,
            prediction_type="batch" if len(payload.records) > 1 else "single",
            input_data_json=make_json_safe({"records": payload.records}),
            output_data_json=make_json_safe({"predictions": outputs}),
            prediction_intervals_json=make_json_safe(intervals_summary),
            summary_text=f"Generated {len(outputs)} prediction(s) using {model_record.algorithm}.",
        )

        return PredictResponse(
            prediction_result_id=saved_res.id,
            model_id=model_record.id,
            task_type=model_record.task_type,
            algorithm=model_record.algorithm,
            target_column=model_record.target_column,
            predictions=make_json_safe(outputs),
            limitations=model_record.limitations,
            created_at=saved_res.created_at,
        )

    def forecast(
        self, db: Session, user: User, payload: ForecastRequest
    ) -> ForecastResponse:
        dataset, version, df = self.dataset_service.load_version_dataframe(
            db, user, payload.dataset_id, version_id=payload.version_id
        )
        fc_result = run_time_series_forecast(
            df,
            date_column=payload.date_column,
            target_column=payload.target_column,
            horizon=payload.horizon,
            aggregation=payload.aggregation,
            preferred_algorithm=payload.algorithm,
        )

        limitations = (
            f"Evaluated chronologically on {fc_result['train_periods']} training and "
            f"{fc_result['test_periods']} holdout {fc_result['granularity']} periods "
            f"(holdout RMSE={fc_result['best_metrics']['rmse']}). "
            "Time-series forecasts extrapolate past structure and carry widening 95% uncertainty intervals over longer horizons."
        )
        if fc_result.get("notes"):
            limitations += " " + " ".join(fc_result["notes"])

        model_id = None
        if payload.save_model:
            artifact_path = self.registry.save_artifact(
                user_id=user.id,
                dataset_id=dataset.id,
                task_type="forecasting",
                algorithm=fc_result["best_algorithm"],
                payload=fc_result["model_artifact"],
            )
            saved_model = self.pred_repo.create_model(
                db,
                user_id=user.id,
                dataset_id=dataset.id,
                version_id=version.id,
                task_type="forecasting",
                algorithm=fc_result["best_algorithm"],
                model_name=f"{fc_result['best_display_name']} — {payload.target_column}",
                target_column=payload.target_column,
                feature_columns_json=[payload.date_column],
                date_column=payload.date_column,
                artifact_path=str(artifact_path),
                metrics_json=fc_result["best_metrics"],
                comparison_results_json=fc_result["comparison_results"],
                feature_importance_json=[],
                performance_chart_json=fc_result["performance_chart"],
                limitations=limitations,
                is_recommended=True,
            )
            model_id = saved_model.id

        # Record prediction output if model saved or link to latest model if needed
        if model_id is not None:
            saved_pred = self.pred_repo.record_prediction_result(
                db,
                user_id=user.id,
                model_id=model_id,
                dataset_id=dataset.id,
                prediction_type="forecast",
                input_data_json=make_json_safe(payload.model_dump()),
                output_data_json=make_json_safe({"forecasts": fc_result["forecasts"]}),
                prediction_intervals_json={"level": 0.95},
                summary_text=f"Forecasted {payload.horizon} {fc_result['granularity']} for {payload.target_column}.",
            )
            pred_res_id = saved_pred.id
        else:
            pred_res_id = 0

        return ForecastResponse(
            model_id=model_id,
            prediction_result_id=pred_res_id,
            dataset_id=dataset.id,
            version_id=version.id,
            date_column=payload.date_column,
            target_column=payload.target_column,
            best_algorithm=fc_result["best_algorithm"],
            best_display_name=fc_result["best_display_name"],
            metrics=fc_result["best_metrics"],
            comparison_results=fc_result["comparison_results"],
            granularity=fc_result["granularity"],
            train_periods=fc_result["train_periods"],
            test_periods=fc_result["test_periods"],
            historical=fc_result["historical"],
            forecasts=fc_result["forecasts"],
            performance_chart=fc_result["performance_chart"],
            limitations=limitations,
        )

    def list_models(
        self, db: Session, user: User, *, dataset_id: int | None = None
    ) -> list[PredictionModelResponse]:
        models = self.pred_repo.list_for_user(db, user.id, dataset_id=dataset_id)
        return [PredictionModelResponse.model_validate(m) for m in models]

    def get_model(self, db: Session, user: User, model_id: int) -> PredictionModelResponse:
        model = self.pred_repo.get_owned_model(db, model_id, user.id)
        return PredictionModelResponse.model_validate(model)

    def delete_model(self, db: Session, user: User, model_id: int) -> None:
        model = self.pred_repo.get_owned_model(db, model_id, user.id)
        artifact_path = model.artifact_path
        self.pred_repo.delete(db, model)
        self.registry.delete_artifact(user_id=user.id, artifact_path=artifact_path)

    @staticmethod
    def _extract_raw_feature_names(model_features: list[str]) -> list[str]:
        seen: list[str] = []
        for f in model_features:
            if "__" in f and f.rsplit("__", 1)[1] in ("year", "month", "dayofweek"):
                orig = f.rsplit("__", 1)[0]
            else:
                orig = f
            if orig not in seen:
                seen.append(orig)
        return seen
