"""Prometheus metrics endpoint for scraping application state."""

from fastapi import APIRouter, Depends, Response

from app.api.dependencies import get_metrics_service
from app.services.metrics_service import MetricsService

router = APIRouter()


@router.get("/metrics", summary="Prometheus metrics")
def get_metrics(metrics_service: MetricsService = Depends(get_metrics_service)) -> Response:
    """Return a Prometheus exposition payload after refreshing gauges."""
    return metrics_service.render_metrics()
