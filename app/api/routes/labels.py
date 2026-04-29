"""Endpoints for delayed labels and label-based performance monitoring."""

from fastapi import APIRouter, Depends

from app.api.dependencies import get_delayed_label_service
from app.api.schemas.pipeline import (
    DelayedLabelPerformanceResponse,
    DelayedLabelRequest,
    DelayedLabelResponse,
)
from app.api.security import require_api_key
from app.services.delayed_label_service import DelayedLabelService

router = APIRouter()


@router.post("/labels/delayed", response_model=DelayedLabelResponse, summary="Record delayed label")
def record_delayed_label(
    payload: DelayedLabelRequest,
    _authorized: None = Depends(require_api_key),
    delayed_label_service: DelayedLabelService = Depends(get_delayed_label_service),
) -> DelayedLabelResponse:
    """Store a delayed ground-truth label and capture the current model prediction."""
    return delayed_label_service.record_label(payload)


@router.get(
    "/labels/performance",
    response_model=DelayedLabelPerformanceResponse,
    summary="Get delayed-label performance snapshot",
)
def get_delayed_label_performance(
    delayed_label_service: DelayedLabelService = Depends(get_delayed_label_service),
) -> DelayedLabelPerformanceResponse:
    """Return windowed accuracy from delayed labels."""
    return delayed_label_service.render_performance_snapshot()