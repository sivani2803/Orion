"""Predictive intelligence API endpoints (/api/v1/predictions)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.schemas.common import JobStatusResponse, MessageResponse
from app.schemas.prediction import (
    ForecastRequest,
    ForecastResponse,
    PredictRequest,
    PredictResponse,
    PredictionModelResponse,
    TrainModelRequest,
)
from app.services.prediction_service import PredictionService
from app.utils.job_manager import job_manager

router = APIRouter(prefix="/predictions", tags=["Predictions & Forecasting"])
_pred_service = PredictionService()


@router.post(
    "/train",
    response_model=PredictionModelResponse,
    summary="Train and compare regression or classification ML models on a dataset",
)
def train_model(
    payload: TrainModelRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PredictionModelResponse:
    return _pred_service.train_model(db, current_user, payload)


@router.post(
    "/predict",
    response_model=PredictResponse,
    summary="Generate predictions and uncertainty intervals from a persisted ML model",
)
def predict_records(
    payload: PredictRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PredictResponse:
    return _pred_service.predict(db, current_user, payload)


@router.post(
    "/forecast",
    response_model=ForecastResponse,
    summary="Run chronological time-series forecasting with Linear Trend, Exponential Smoothing, and ARIMA",
)
def forecast_series(
    payload: ForecastRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ForecastResponse:
    return _pred_service.forecast(db, current_user, payload)


@router.get(
    "/models",
    response_model=list[PredictionModelResponse],
    summary="List trained ML and forecasting models owned by the user",
)
def list_models(
    dataset_id: int | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[PredictionModelResponse]:
    return _pred_service.list_models(db, current_user, dataset_id=dataset_id)


@router.get(
    "/models/{model_id}",
    response_model=PredictionModelResponse,
    summary="Get detailed evaluation metrics, comparison table, and feature importance for a model",
)
def get_model(
    model_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PredictionModelResponse:
    return _pred_service.get_model(db, current_user, model_id)


@router.delete(
    "/models/{model_id}",
    response_model=MessageResponse,
    summary="Delete a trained model and its stored artifact",
)
def delete_model(
    model_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    _pred_service.delete_model(db, current_user, model_id)
    return MessageResponse(message=f"Model {model_id} deleted successfully.")
