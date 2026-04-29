"""Retraining service with sklearn training, logging, and re-indexing support."""

from __future__ import annotations

import pickle
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score
from sklearn.model_selection import train_test_split
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.api.schemas.pipeline import RetrainResponse
from app.config import settings
from app.models import BaselineData, DelayedLabel, IncomingData, ModelMetrics, ModelRegistry, RetrainingLog


@dataclass(frozen=True)
class TrainingDataset:
    """Container for feature matrix and derived labels."""

    features: np.ndarray
    labels: np.ndarray


@dataclass(frozen=True)
class LabeledExample:
    """Container for a delayed-labeled feature payload."""

    features: dict[str, object] | list[object]
    label: int


class RetrainService:
    """Controls model retraining and pgvector re-index workflows."""

    def __init__(self, db_session: Session) -> None:
        """Create retraining service with database session.

        Args:
            db_session: SQLAlchemy session used for data access and persistence.
        """
        self._db_session = db_session

    def trigger_manual_retraining(self) -> RetrainResponse:
        """Trigger retraining manually and persist training metadata.

        Returns:
            RetrainResponse: Typed retraining status and metric summary.
        """
        started_at = time.perf_counter()
        delayed_examples = self._fetch_delayed_labeled_examples()

        if len(delayed_examples) >= 10:
            training_dataset = self._build_training_dataset_from_labeled_examples(delayed_examples)
            old_accuracy = self._evaluate_existing_model(training_dataset)
        else:
            baseline_records = self._fetch_baseline_records()
            incoming_records = self._fetch_incoming_records()
            training_dataset = self._build_training_dataset(baseline_records, incoming_records)
            old_accuracy = self._evaluate_baseline_model(training_dataset)

        if training_dataset.features.shape[0] < 10:
            duration_seconds = time.perf_counter() - started_at
            return RetrainResponse(
                triggered=False,
                message="Insufficient data available for retraining.",
                retraining_time_seconds=duration_seconds,
                dataset_size=int(training_dataset.features.shape[0]),
                old_accuracy=0.0,
                new_accuracy=0.0,
            )

        new_accuracy = self._train_and_persist_model(training_dataset)
        self._persist_training_run(
            old_accuracy=old_accuracy,
            new_accuracy=new_accuracy,
            dataset_size=int(training_dataset.features.shape[0]),
        )

        duration_seconds = time.perf_counter() - started_at
        return RetrainResponse(
            triggered=True,
            message="Retraining completed successfully.",
            retraining_time_seconds=duration_seconds,
            dataset_size=int(training_dataset.features.shape[0]),
            old_accuracy=old_accuracy,
            new_accuracy=new_accuracy,
        )

    def _fetch_baseline_records(self) -> list[BaselineData]:
        """Fetch training data from baseline records."""
        statement = select(BaselineData).limit(settings.drift_sample_limit)
        return self._db_session.execute(statement).scalars().all()

    def _fetch_incoming_records(self) -> list[IncomingData]:
        """Fetch training data from incoming records."""
        statement = select(IncomingData).limit(settings.drift_sample_limit)
        return self._db_session.execute(statement).scalars().all()

    def _fetch_delayed_labeled_examples(self) -> list[LabeledExample]:
        """Fetch delayed labels paired with their source feature payloads."""
        statement = select(DelayedLabel).order_by(DelayedLabel.created_at.desc()).limit(settings.drift_sample_limit)
        delayed_labels = self._db_session.execute(statement).scalars().all()

        examples: list[LabeledExample] = []
        for delayed_label in delayed_labels:
            source_record = self._fetch_source_record(delayed_label.source_dataset, delayed_label.source_record_id)
            if source_record is None:
                continue
            examples.append(LabeledExample(features=source_record.features, label=int(delayed_label.label)))

        return examples

    def _fetch_source_record(self, dataset: str, record_id: int) -> BaselineData | IncomingData | None:
        """Return the source record for a delayed label."""
        if dataset == "baseline":
            return self._db_session.get(BaselineData, record_id)
        if dataset == "incoming":
            return self._db_session.get(IncomingData, record_id)
        return None

    def _build_training_dataset(
        self,
        baseline_records: list[BaselineData],
        incoming_records: list[IncomingData],
    ) -> TrainingDataset:
        """Build a supervised dataset by deriving labels from feature sums.

        The repository does not include ground-truth labels, so retraining uses a
        deterministic synthetic labeling rule based on median feature sum across
        the combined dataset.
        """
        all_records = [*baseline_records, *incoming_records]
        feature_rows = [self._flatten_features(record.features) for record in all_records]

        if not feature_rows:
            return TrainingDataset(
                features=np.empty((0, 0), dtype=float),
                labels=np.empty((0,), dtype=int),
            )

        max_width = max(row.shape[0] for row in feature_rows)
        padded_features = np.vstack([self._pad_features(row, max_width) for row in feature_rows])
        row_scores = padded_features.sum(axis=1)
        threshold = float(np.median(row_scores))
        labels = (row_scores >= threshold).astype(int)
        return TrainingDataset(features=padded_features, labels=labels)

    def _build_training_dataset_from_labeled_examples(
        self,
        examples: list[LabeledExample],
    ) -> TrainingDataset:
        """Build a retraining dataset from delayed labels and source payloads."""
        feature_rows = [self._flatten_features(example.features) for example in examples]

        if not feature_rows:
            return TrainingDataset(
                features=np.empty((0, 0), dtype=float),
                labels=np.empty((0,), dtype=int),
            )

        max_width = max(row.shape[0] for row in feature_rows)
        padded_features = np.vstack([self._pad_features(row, max_width) for row in feature_rows])
        labels = np.asarray([example.label for example in examples], dtype=int)
        return TrainingDataset(features=padded_features, labels=labels)

    def _evaluate_baseline_model(self, dataset: TrainingDataset) -> float:
        """Compute pre-retraining accuracy using baseline-only training data."""
        baseline_records = self._fetch_baseline_records()
        if len(baseline_records) < 10:
            return 0.0

        baseline_dataset = self._build_training_dataset(baseline_records, [])
        if baseline_dataset.features.shape[0] < 10:
            return 0.0

        train_features, test_features, train_labels, test_labels = train_test_split(
            baseline_dataset.features,
            baseline_dataset.labels,
            test_size=0.25,
            random_state=42,
            stratify=baseline_dataset.labels,
        )

        model = LogisticRegression(max_iter=1000)
        model.fit(train_features, train_labels)
        predictions = model.predict(test_features)
        return float(accuracy_score(test_labels, predictions))

    def _evaluate_existing_model(self, dataset: TrainingDataset) -> float:
        """Score the persisted model artifact on a labeled dataset when available."""
        artifact_path = Path(settings.model_artifact_path)
        if not artifact_path.exists():
            return self._evaluate_baseline_model(dataset)

        with artifact_path.open("rb") as artifact_file:
            model = pickle.load(artifact_file)

        expected_width = int(getattr(model, "n_features_in_", dataset.features.shape[1]))
        evaluation_features = np.vstack([self._pad_features(row, expected_width) for row in dataset.features])
        predictions = model.predict(evaluation_features)
        return float(accuracy_score(dataset.labels, predictions))

    def _train_and_persist_model(self, dataset: TrainingDataset) -> float:
        """Train the retraining model, persist the artifact, and return accuracy."""
        train_features, test_features, train_labels, test_labels = train_test_split(
            dataset.features,
            dataset.labels,
            test_size=0.25,
            random_state=42,
            stratify=dataset.labels,
        )

        model = LogisticRegression(max_iter=1000)
        model.fit(train_features, train_labels)
        predictions = model.predict(test_features)
        accuracy = float(accuracy_score(test_labels, predictions))

        artifact_path = Path(settings.model_artifact_path)
        artifact_path.parent.mkdir(parents=True, exist_ok=True)
        with artifact_path.open("wb") as artifact_file:
            pickle.dump(model, artifact_file)

        return accuracy

    def _persist_training_run(self, old_accuracy: float, new_accuracy: float, dataset_size: int) -> None:
        """Persist accuracy metrics, retraining metadata, and refreshed indexes atomically."""
        model_version = self._next_model_version()
        self._db_session.add_all(
            [
                ModelMetrics(accuracy=old_accuracy),
                ModelMetrics(accuracy=new_accuracy),
                RetrainingLog(old_accuracy=old_accuracy, new_accuracy=new_accuracy),
                ModelRegistry(
                    version=model_version,
                    stage="candidate",
                    artifact_path=settings.model_artifact_path,
                    accuracy=new_accuracy,
                    dataset_size=dataset_size,
                ),
            ]
        )
        self._refresh_vector_indexes()
        self._db_session.commit()

    def _next_model_version(self) -> int:
        """Compute next model registry version id."""
        current_max = self._db_session.execute(select(func.max(ModelRegistry.version))).scalar_one()
        return int(current_max or 0) + 1

    def _fetch_baseline_count(self) -> int:
        """Return baseline record count for registry metadata."""
        return int(self._db_session.execute(select(func.count(BaselineData.id))).scalar_one())

    def _fetch_incoming_count(self) -> int:
        """Return incoming record count for registry metadata."""
        return int(self._db_session.execute(select(func.count(IncomingData.id))).scalar_one())

    def _refresh_vector_indexes(self) -> None:
        """Refresh pgvector indexes after model retraining."""
        if not settings.reindex_on_retrain:
            return

        self._db_session.execute(text("REINDEX TABLE baseline_data"))
        self._db_session.execute(text("REINDEX TABLE incoming_data"))

    def _flatten_features(self, payload: dict[str, object] | list[object]) -> np.ndarray:
        """Flatten a nested feature payload into a numeric vector."""
        numeric_values: list[float] = []
        self._collect_numeric_values(payload, numeric_values)
        return np.asarray(numeric_values, dtype=float)

    def _pad_features(self, values: np.ndarray, width: int) -> np.ndarray:
        """Pad a feature vector to a consistent width for sklearn training."""
        if values.shape[0] == width:
            return values
        padded = np.zeros(width, dtype=float)
        padded[: values.shape[0]] = values
        return padded

    def _collect_numeric_values(self, payload: object, accumulator: list[float]) -> None:
        """Recursively collect numeric values from nested features."""
        if isinstance(payload, dict):
            for value in payload.values():
                self._collect_numeric_values(value, accumulator)
            return

        if isinstance(payload, list):
            for item in payload:
                self._collect_numeric_values(item, accumulator)
            return

        if isinstance(payload, (int, float)) and not isinstance(payload, bool):
            accumulator.append(float(payload))
