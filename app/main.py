"""FastAPI entrypoint for the Drift-Aware ML Monitoring Pipeline."""

from fastapi import FastAPI

from app.api.middleware import RequestContextMiddleware
from app.api.routes.home import router as home_router
from app.api.router import api_router
from app.config import settings
from app.core.constants import SERVICE_VERSION
from app.core.logging import configure_logging
from app.core.tracing import configure_tracing
from app.db import initialize_database
from app.db.session import SessionLocal


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    configure_logging()
    configure_tracing()
    app_instance = FastAPI(
        title=settings.app_name,
        version=SERVICE_VERSION,
        description=(
            "Production-grade monitoring and retraining API for data drift, "
            "embedding shift, and model performance degradation."
        ),
    )
    app_instance.state.session_factory = SessionLocal
    app_instance.add_middleware(RequestContextMiddleware)
    app_instance.include_router(home_router)
    app_instance.include_router(api_router)

    @app_instance.on_event("startup")
    def on_startup() -> None:
        """Initialize database schema and extensions at service startup."""
        initialize_database()

    return app_instance


app = create_app()
