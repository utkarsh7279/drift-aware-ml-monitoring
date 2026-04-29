"""Dependency providers for API routes."""

from fastapi import Depends
from sqlalchemy.orm import Session

from app.db import get_db_session
from app.services.data_service import DataService
from app.services.delayed_label_service import DelayedLabelService
from app.services.drift_service import DriftService
from app.services.embedding_service import EmbeddingService
from app.services.model_registry_service import ModelRegistryService
from app.services.metrics_service import MetricsService
from app.services.retrain_service import RetrainService
from app.services.retraining_job_service import RetrainingJobService


def get_embedding_service() -> EmbeddingService:
    """Provide embedding service instance."""
    return EmbeddingService()


def get_data_service(
    db_session: Session = Depends(get_db_session),
    embedding_service: EmbeddingService = Depends(get_embedding_service),
) -> DataService:
    """Provide data ingestion service instance."""
    return DataService(db_session=db_session, embedding_service=embedding_service)


def get_drift_service(db_session: Session = Depends(get_db_session)) -> DriftService:
    """Provide drift service instance."""
    return DriftService(db_session=db_session)


def get_delayed_label_service(db_session: Session = Depends(get_db_session)) -> DelayedLabelService:
    """Provide delayed-label service instance."""
    return DelayedLabelService(db_session=db_session)


def get_retrain_service(db_session: Session = Depends(get_db_session)) -> RetrainService:
    """Provide retraining service instance."""
    return RetrainService(db_session=db_session)


def get_metrics_service(
    db_session: Session = Depends(get_db_session),
    drift_service: DriftService = Depends(get_drift_service),
) -> MetricsService:
    """Provide metrics export service instance."""
    return MetricsService(db_session=db_session, drift_service=drift_service)


def get_retraining_job_service(
    db_session: Session = Depends(get_db_session),
) -> RetrainingJobService:
    """Provide asynchronous retraining job service."""
    return RetrainingJobService(db_session=db_session)


def get_model_registry_service(
    db_session: Session = Depends(get_db_session),
) -> ModelRegistryService:
    """Provide model registry service."""
    return ModelRegistryService(db_session=db_session)
