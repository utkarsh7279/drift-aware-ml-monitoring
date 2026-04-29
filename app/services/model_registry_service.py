"""Service for model registry lookup and lifecycle metadata access."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.schemas.pipeline import ModelVersionResponse
from app.models import ModelRegistry


class ModelRegistryService:
    """Provides read-only access to model registry state."""

    def __init__(self, db_session: Session) -> None:
        """Create service with request-scoped DB session."""
        self._db_session = db_session

    def get_latest_model(self) -> ModelVersionResponse | None:
        """Fetch the latest registered model entry."""
        statement = select(ModelRegistry).order_by(ModelRegistry.version.desc()).limit(1)
        latest_model = self._db_session.execute(statement).scalars().first()
        if latest_model is None:
            return None

        return ModelVersionResponse(
            version=latest_model.version,
            stage=latest_model.stage,
            artifact_path=latest_model.artifact_path,
            accuracy=latest_model.accuracy,
            dataset_size=latest_model.dataset_size,
            created_at=latest_model.created_at,
        )
