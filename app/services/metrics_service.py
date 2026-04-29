"""Service for refreshing and exporting Prometheus metrics."""

from __future__ import annotations

from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from fastapi import Response

from app.api.schemas.pipeline import DriftResponse
from app.monitoring.metrics import (
    ACCURACY,
    DATA_VOLUME,
    DELAYED_LABEL_ACCURACY_DROP,
    DELAYED_LABEL_BASELINE_ACCURACY,
    DELAYED_LABEL_RECENT_ACCURACY,
    DELAYED_LABEL_SAMPLE_SIZE,
    DRIFT_SCORE,
    FEATURE_DRIFT_DETECTED,
    FEATURE_DRIFT_KS_P_VALUE,
    FEATURE_DRIFT_MEAN_DELTA,
    KS_P_VALUE,
    RETRAINING_TRIGGER_COUNT,
)
from app.models import BaselineData, IncomingData, ModelMetrics, RetrainingLog
from app.services.delayed_label_service import DelayedLabelService
from app.services.drift_service import DriftService


class MetricsService:
    """Refreshes live gauges from database state and exports Prometheus payloads."""

    def __init__(self, db_session: Session, drift_service: DriftService) -> None:
        """Create the service with database and drift dependencies."""
        self._db_session = db_session
        self._drift_service = drift_service
        self._delayed_label_service = DelayedLabelService(db_session=db_session)

    def render_metrics(self) -> Response:
        """Refresh metrics from current database state and return Prometheus text output."""
        self._refresh_metrics_snapshot()
        return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)

    def _refresh_metrics_snapshot(self) -> None:
        """Populate Prometheus gauges from latest stored application state."""
        drift_snapshot: DriftResponse = self._drift_service.compute_drift_snapshot()
        delayed_label_snapshot = self._delayed_label_service.compute_performance_snapshot()
        latest_accuracy = self._get_latest_accuracy()
        retraining_trigger_count = self._get_retraining_trigger_count()
        data_volume = self._get_data_volume()

        KS_P_VALUE.set(drift_snapshot.ks_p_value)
        DRIFT_SCORE.set(max(drift_snapshot.embedding_drift_score, 1.0 - drift_snapshot.ks_p_value))
        ACCURACY.set(latest_accuracy)
        DELAYED_LABEL_BASELINE_ACCURACY.set(delayed_label_snapshot.baseline_accuracy)
        DELAYED_LABEL_RECENT_ACCURACY.set(delayed_label_snapshot.recent_accuracy)
        DELAYED_LABEL_ACCURACY_DROP.set(delayed_label_snapshot.accuracy_drop)
        DELAYED_LABEL_SAMPLE_SIZE.set(float(delayed_label_snapshot.sample_size))
        RETRAINING_TRIGGER_COUNT.set(retraining_trigger_count)
        DATA_VOLUME.set(data_volume)

        FEATURE_DRIFT_KS_P_VALUE.clear()
        FEATURE_DRIFT_MEAN_DELTA.clear()
        FEATURE_DRIFT_DETECTED.clear()
        for diagnostic in drift_snapshot.feature_drift_diagnostics:
            feature_index = str(diagnostic.feature_index)
            FEATURE_DRIFT_KS_P_VALUE.labels(feature_index=feature_index).set(diagnostic.ks_p_value)
            FEATURE_DRIFT_MEAN_DELTA.labels(feature_index=feature_index).set(diagnostic.mean_delta)
            FEATURE_DRIFT_DETECTED.labels(feature_index=feature_index).set(
                1.0 if diagnostic.drift_detected else 0.0
            )

    def _get_latest_accuracy(self) -> float:
        """Read the latest model accuracy, defaulting to zero if unavailable."""
        statement = select(ModelMetrics.accuracy).order_by(ModelMetrics.timestamp.desc()).limit(1)
        latest_accuracy = self._db_session.execute(statement).scalars().first()
        return float(latest_accuracy or 0.0)

    def _get_retraining_trigger_count(self) -> float:
        """Count retraining events for the retraining trigger metric."""
        statement = select(func.count(RetrainingLog.id))
        retraining_trigger_count = self._db_session.execute(statement).scalar_one()
        return float(retraining_trigger_count)

    def _get_data_volume(self) -> float:
        """Count baseline and incoming rows for the data volume metric."""
        baseline_count = self._db_session.execute(select(func.count(BaselineData.id))).scalar_one()
        incoming_count = self._db_session.execute(select(func.count(IncomingData.id))).scalar_one()
        return float(baseline_count + incoming_count)
