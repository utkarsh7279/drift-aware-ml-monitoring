"""Drift detection service with statistical and embedding drift checks."""

from __future__ import annotations

from typing import Any

import numpy as np
from scipy.stats import ks_2samp
from sklearn.metrics.pairwise import cosine_similarity
from sqlalchemy import Select, select
from sqlalchemy.orm import Session

from app.api.schemas.pipeline import DriftResponse, FeatureDriftDiagnostic
from app.config import settings
from app.models import BaselineData, DriftLog, IncomingData, ModelMetrics
from app.services.delayed_label_service import DelayedLabelService
from app.services.feature_utils import build_aligned_feature_matrix, flatten_numeric_payload


class DriftService:
    """Provides drift status retrieval and drift computation orchestration."""

    def __init__(self, db_session: Session) -> None:
        """Create service with active database session.

        Args:
            db_session: SQLAlchemy session used for reads/writes.
        """
        self._db_session = db_session
        self._delayed_label_service = DelayedLabelService(db_session=db_session)

    def get_current_drift_metrics(self) -> DriftResponse:
        """Compute, persist, and return the current drift metrics snapshot.

        Returns:
            DriftResponse: Typed drift output with statistical, embedding, and
            performance drift indicators.
        """
        drift_response = self.compute_drift_snapshot()
        self._log_drift_result(
            ks_p_value=drift_response.ks_p_value,
            drift_detected=drift_response.drift_detected,
        )
        return drift_response

    def compute_drift_snapshot(self) -> DriftResponse:
        """Compute the current drift metrics without persisting a drift log."""
        baseline_records = self._fetch_baseline_records()
        incoming_records = self._fetch_incoming_records()

        ks_p_value, statistical_drift_detected = self._compute_statistical_drift(
            baseline_records=baseline_records,
            incoming_records=incoming_records,
        )
        embedding_drift_score, embedding_drift_detected = self._compute_embedding_drift(
            baseline_records=baseline_records,
            incoming_records=incoming_records,
        )
        feature_diagnostics = self._compute_feature_diagnostics(baseline_records, incoming_records)
        performance_drift_detected = self._compute_performance_drift()
        drift_detected = (
            statistical_drift_detected
            or embedding_drift_detected
            or any(diagnostic.drift_detected for diagnostic in feature_diagnostics)
        )

        return DriftResponse(
            ks_p_value=ks_p_value,
            drift_detected=drift_detected,
            embedding_drift_score=embedding_drift_score,
            performance_drift_detected=performance_drift_detected,
            feature_drift_diagnostics=feature_diagnostics,
        )

    def _fetch_baseline_records(self) -> list[BaselineData]:
        """Fetch a bounded baseline sample for drift computations."""
        statement: Select[tuple[BaselineData]] = (
            select(BaselineData)
            .order_by(BaselineData.created_at.desc())
            .limit(settings.drift_sample_limit)
        )
        return self._db_session.execute(statement).scalars().all()

    def _fetch_incoming_records(self) -> list[IncomingData]:
        """Fetch a bounded incoming sample for drift computations."""
        statement: Select[tuple[IncomingData]] = (
            select(IncomingData)
            .order_by(IncomingData.created_at.desc())
            .limit(settings.drift_sample_limit)
        )
        return self._db_session.execute(statement).scalars().all()

    def _compute_statistical_drift(
        self,
        baseline_records: list[BaselineData],
        incoming_records: list[IncomingData],
    ) -> tuple[float, bool]:
        """Run K-S test for baseline vs incoming scalar feature distributions."""
        baseline_values = self._flatten_feature_distribution(
            [record.features for record in baseline_records]
        )
        incoming_values = self._flatten_feature_distribution(
            [record.features for record in incoming_records]
        )

        if (
            len(baseline_values) < settings.min_drift_sample_size
            or len(incoming_values) < settings.min_drift_sample_size
        ):
            return 1.0, False

        ks_result = ks_2samp(baseline_values, incoming_values)
        ks_p_value = float(ks_result.pvalue)
        drift_detected = ks_p_value < settings.ks_p_value_threshold
        return ks_p_value, drift_detected

    def _compute_feature_diagnostics(
        self,
        baseline_records: list[BaselineData],
        incoming_records: list[IncomingData],
    ) -> list[FeatureDriftDiagnostic]:
        """Compute per-feature drift diagnostics across aligned feature columns."""
        baseline_matrix = build_aligned_feature_matrix([record.features for record in baseline_records])
        incoming_matrix = build_aligned_feature_matrix([record.features for record in incoming_records])

        if baseline_matrix.size == 0 or incoming_matrix.size == 0:
            return []

        max_width = max(baseline_matrix.shape[1], incoming_matrix.shape[1])
        diagnostics: list[FeatureDriftDiagnostic] = []

        for feature_index in range(max_width):
            baseline_values = (
                baseline_matrix[:, feature_index]
                if feature_index < baseline_matrix.shape[1]
                else np.zeros(baseline_matrix.shape[0], dtype=float)
            )
            incoming_values = (
                incoming_matrix[:, feature_index]
                if feature_index < incoming_matrix.shape[1]
                else np.zeros(incoming_matrix.shape[0], dtype=float)
            )

            if (
                baseline_values.size < settings.min_drift_sample_size
                or incoming_values.size < settings.min_drift_sample_size
            ):
                continue

            ks_result = ks_2samp(baseline_values, incoming_values)
            ks_p_value = float(ks_result.pvalue)
            baseline_mean = float(np.mean(baseline_values))
            incoming_mean = float(np.mean(incoming_values))

            diagnostics.append(
                FeatureDriftDiagnostic(
                    feature_index=feature_index,
                    ks_p_value=ks_p_value,
                    drift_detected=ks_p_value < settings.ks_p_value_threshold,
                    baseline_mean=baseline_mean,
                    incoming_mean=incoming_mean,
                    mean_delta=incoming_mean - baseline_mean,
                )
            )

        return diagnostics

    def _compute_embedding_drift(
        self,
        baseline_records: list[BaselineData],
        incoming_records: list[IncomingData],
    ) -> tuple[float, bool]:
        """Compute embedding drift by cosine distance between mean vectors."""
        if (
            len(baseline_records) < settings.min_drift_sample_size
            or len(incoming_records) < settings.min_drift_sample_size
        ):
            return 0.0, False

        baseline_embeddings = np.asarray([record.embedding for record in baseline_records], dtype=float)
        incoming_embeddings = np.asarray([record.embedding for record in incoming_records], dtype=float)

        baseline_mean = baseline_embeddings.mean(axis=0)
        incoming_mean = incoming_embeddings.mean(axis=0)

        cosine_score = float(
            cosine_similarity(
                baseline_mean.reshape(1, -1),
                incoming_mean.reshape(1, -1),
            )[0][0]
        )
        embedding_drift_score = max(0.0, 1.0 - cosine_score)
        drift_detected = embedding_drift_score > settings.embedding_drift_threshold
        return embedding_drift_score, drift_detected

    def _compute_performance_drift(self) -> bool:
        """Detect model performance degradation from delayed labels or accuracy history."""
        delayed_snapshot = self._delayed_label_service.compute_performance_snapshot()
        total_window = settings.delayed_label_recent_window + settings.delayed_label_baseline_window
        if delayed_snapshot.sample_size >= total_window:
            return delayed_snapshot.performance_drift_detected

        required_points = settings.performance_recent_window + settings.performance_baseline_window
        statement: Select[tuple[float]] = (
            select(ModelMetrics.accuracy)
            .order_by(ModelMetrics.timestamp.desc())
            .limit(required_points)
        )
        accuracies = list(self._db_session.execute(statement).scalars().all())

        if len(accuracies) < required_points:
            return False

        recent_values = np.asarray(accuracies[: settings.performance_recent_window], dtype=float)
        baseline_values = np.asarray(
            accuracies[
                settings.performance_recent_window : settings.performance_recent_window
                + settings.performance_baseline_window
            ],
            dtype=float,
        )

        recent_mean = float(recent_values.mean())
        baseline_mean = float(baseline_values.mean())
        accuracy_drop = baseline_mean - recent_mean
        return accuracy_drop > settings.performance_drop_threshold

    def _log_drift_result(self, ks_p_value: float, drift_detected: bool) -> None:
        """Persist drift summary log for observability and auditing."""
        drift_log = DriftLog(ks_p_value=ks_p_value, drift_detected=drift_detected)
        self._db_session.add(drift_log)
        self._db_session.commit()

    def _flatten_feature_distribution(self, feature_payloads: list[dict[str, Any] | list[Any]]) -> np.ndarray:
        """Flatten heterogeneous feature payloads into a numeric 1D array."""
        numeric_values: list[float] = []
        for payload in feature_payloads:
            numeric_values.extend(flatten_numeric_payload(payload))
        return np.asarray(numeric_values, dtype=float)
