"""Top-level API router configuration."""

from fastapi import APIRouter

from app.api.routes.health import router as health_router
from app.api.routes.labels import router as labels_router
from app.api.routes.metrics import router as metrics_router
from app.api.routes.pipeline import router as pipeline_router
from app.core.constants import API_V1_PREFIX

api_router = APIRouter(prefix=API_V1_PREFIX)
api_router.include_router(health_router, tags=["health"])
api_router.include_router(metrics_router, tags=["monitoring"])
api_router.include_router(labels_router, tags=["monitoring"])
api_router.include_router(pipeline_router, prefix="", tags=["pipeline"])
