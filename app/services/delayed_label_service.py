"""Delayed label recording and performance evaluation."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import pickle

import numpy as np
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.schemas.pipeline import (
    DelayedLabelPerformanceResponse,
    DelayedLabelRequest,
    DelayedLabelResponse,
)
from app.config import settings
from app.models import BaselineData, DelayedLabel, IncomingData
from app.services.feature_utils import build_aligned_feature_matrix


@dataclass(frozen=True)
class DelayedLabelPerformanceSnapshot:
    """Internal delayed-label performance snapshot."""

    sample_size: int
    baseline_accuracy: float
    recent_accuracy: float
    accuracy_drop: float
    performance_drift_detected: bool


class DelayedLabelService:
    """Stores delayed labels and evaluates delayed-label performance drift."""

    def __init__(self, db_session: Session) -> None:
        self._db_session = db_session

    def record_label(self, payload: DelayedLabelRequest) -> DelayedLabelResponse:
        """Persist a delayed label and return the stored record metadata."""
        source_record = self._fetch_source_record(payload.source_dataset, payload.source_record_id)
        feature_vector = build_aligned_feature_matrix([source_record.features])[0].tolist()
        model_prediction = self._predict_label(feature_vector)

        delayed_label = DelayedLabel(
            source_dataset=payload.source_dataset,
            source_record_id=payload.source_record_id,
            label=payload.label,
        )
        self._db_session.add(delayed_label)
        self._db_session.commit()
        self._db_session.refresh(delayed_label)

        return DelayedLabelResponse(
            label_id=delayed_label.id,
            source_dataset=delayed_label.source_dataset,
            source_record_id=delayed_label.source_record_id,
            label=delayed_label.label,
            model_prediction=model_prediction,
            created_at=delayed_label.created_at,
        )

    def compute_performance_snapshot(self) -> DelayedLabelPerformanceSnapshot:
        """Evaluate delayed-label accuracy over recent and baseline windows."""
        total_window = settings.delayed_label_recent_window + settings.delayed_label_baseline_window
        delayed_labels = self._db_session.execute(
            select(DelayedLabel).order_by(DelayedLabel.created_at.desc()).limit(total_window)
        ).scalars().all()

        if len(delayed_labels) < total_window:
            return DelayedLabelPerformanceSnapshot(
                sample_size=len(delayed_labels),
                baseline_accuracy=0.0,
                recent_accuracy=0.0,
                accuracy_drop=0.0,
                performance_drift_detected=False,
            )

        recent_labels = delayed_labels[: settings.delayed_label_recent_window]
        baseline_labels = delayed_labels[
            settings.delayed_label_recent_window : total_window
        ]
        recent_accuracy = self._compute_label_accuracy(recent_labels)
        baseline_accuracy = self._compute_label_accuracy(baseline_labels)
        accuracy_drop = baseline_accuracy - recent_accuracy

        return DelayedLabelPerformanceSnapshot(
            sample_size=total_window,
            baseline_accuracy=baseline_accuracy,
            recent_accuracy=recent_accuracy,
            accuracy_drop=accuracy_drop,
            performance_drift_detected=accuracy_drop > settings.performance_drop_threshold,
        )

    def render_performance_snapshot(self) -> DelayedLabelPerformanceResponse:
        """Return a typed API response for delayed-label performance drift."""
        snapshot = self.compute_performance_snapshot()
        return DelayedLabelPerformanceResponse(
            sample_size=snapshot.sample_size,
            baseline_accuracy=snapshot.baseline_accuracy,
            recent_accuracy=snapshot.recent_accuracy,
            accuracy_drop=snapshot.accuracy_drop,
            performance_drift_detected=snapshot.performance_drift_detected,
        )

    def _fetch_source_record(self, source_dataset: str, source_record_id: int) -> BaselineData | IncomingData:
        """Load the record that a delayed label refers to."""
        model = BaselineData if source_dataset == "baseline" else IncomingData
        source_record = self._db_session.get(model, source_record_id)
        if source_record is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Source record for delayed label was not found.",
            )
        return source_record

    def _predict_label(self, feature_vector: list[float]) -> int:
        """Generate a prediction using the current model artifact when available."""
        artifact_path = Path(settings.model_artifact_path)
        if artifact_path.exists():
            with artifact_path.open("rb") as artifact_file:
                model = pickle.load(artifact_file)
            expected_width = int(getattr(model, "n_features_in_", len(feature_vector)))
            input_vector = np.asarray(feature_vector, dtype=float)
            if input_vector.shape[0] != expected_width:
                aligned = np.zeros(expected_width, dtype=float)
                slice_width = min(expected_width, input_vector.shape[0])
                aligned[:slice_width] = input_vector[:slice_width]
                input_vector = aligned
            prediction = model.predict(input_vector.reshape(1, -1))[0]
            return int(prediction)

        return int(float(sum(feature_vector)) >= 0.0)

    def _compute_label_accuracy(self, delayed_labels: list[DelayedLabel]) -> float:
        """Calculate prediction accuracy for a window of delayed labels."""
        if not delayed_labels:
            return 0.0

        correct_predictions = 0
        for delayed_label in delayed_labels:
            source_record = self._fetch_source_record(delayed_label.source_dataset, delayed_label.source_record_id)
            feature_vector = build_aligned_feature_matrix([source_record.features])[0].tolist()
            prediction = self._predict_label(feature_vector)
            if prediction == delayed_label.label:
                correct_predictions += 1

        return float(correct_predictions / len(delayed_labels))