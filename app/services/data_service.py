"""Data ingestion service for baseline and incoming record persistence."""

from datetime import datetime, timezone

import math
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.schemas.pipeline import IngestRequest, IngestResponse
from app.config import settings
from app.models import BaselineData, IncomingData, QuarantineData
from app.services.embedding_service import EmbeddingService


class DataService:
    """Handles ingestion workflows and persistence orchestration."""

    def __init__(self, db_session: Session, embedding_service: EmbeddingService) -> None:
        """Initialize data service dependencies.

        Args:
            db_session: SQLAlchemy session for persistence operations.
            embedding_service: Embedding generator used during ingestion.
        """
        self._db_session = db_session
        self._embedding_service = embedding_service

    def ingest(self, payload: IngestRequest) -> IngestResponse:
        """Ingest incoming feature vectors.

        Args:
            payload: Validated ingestion request payload.

        Returns:
            Typed ingestion response contract.
        """
        records_ingested = 0

        for feature_vector in payload.features:
            reason = self._validate_feature_vector(feature_vector)
            if reason is not None:
                self._db_session.add(
                    QuarantineData(dataset=payload.dataset, features=feature_vector, reason=reason)
                )
                continue

            embedding = self._embedding_service.build_embedding(feature_vector)
            if payload.dataset == "baseline":
                self._db_session.add(BaselineData(features=feature_vector, embedding=embedding))
            else:
                self._db_session.add(IncomingData(features=feature_vector, embedding=embedding))
            records_ingested += 1

        self._db_session.commit()

        baseline_count = self._db_session.execute(select(func.count(BaselineData.id))).scalar_one()
        incoming_count = self._db_session.execute(select(func.count(IncomingData.id))).scalar_one()

        return IngestResponse(
            dataset=payload.dataset,
            records_ingested=records_ingested,
            total_baseline_records=int(baseline_count),
            total_incoming_records=int(incoming_count),
            timestamp=datetime.now(tz=timezone.utc),
        )

    def _validate_feature_vector(self, feature_vector: list[float]) -> str | None:
        """Validate feature vector quality and return reason when invalid."""
        if not feature_vector:
            return "empty_feature_vector"

        for value in feature_vector:
            if not math.isfinite(value):
                return "non_finite_value"
            if value < settings.min_feature_value or value > settings.max_feature_value:
                return "value_out_of_range"

        return None
