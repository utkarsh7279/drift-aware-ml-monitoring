"""Unit tests for advanced drift diagnostics and delayed-label performance."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from app.config import settings
from app.services.delayed_label_service import DelayedLabelService
from app.services.drift_service import DriftService
from app.services.feature_utils import build_aligned_feature_matrix


def test_build_aligned_feature_matrix_pads_short_rows() -> None:
    """Feature payloads should align into a zero-padded matrix."""
    matrix = build_aligned_feature_matrix([[1.0, 2.0], [3.0]])

    assert matrix.shape == (2, 2)
    assert matrix[0].tolist() == [1.0, 2.0]
    assert matrix[1].tolist() == [3.0, 0.0]


def test_drift_service_emits_feature_level_diagnostics(monkeypatch) -> None:
    """Per-feature drift diagnostics should be emitted for each aligned column."""
    monkeypatch.setattr(settings, "min_drift_sample_size", 2)
    monkeypatch.setattr(settings, "ks_p_value_threshold", 0.5)

    service = DriftService(db_session=SimpleNamespace())
    baseline_records = [
        SimpleNamespace(features=[0.0, 0.0]),
        SimpleNamespace(features=[0.0, 0.0]),
    ]
    incoming_records = [
        SimpleNamespace(features=[0.0, 1.0]),
        SimpleNamespace(features=[0.0, 1.0]),
    ]

    diagnostics = service._compute_feature_diagnostics(baseline_records, incoming_records)

    assert len(diagnostics) == 2
    assert diagnostics[0].baseline_mean == 0.0
    assert diagnostics[0].incoming_mean == 0.0
    assert diagnostics[1].incoming_mean == 1.0
    assert diagnostics[1].drift_detected is True


def test_delayed_label_service_computes_performance_snapshot(monkeypatch) -> None:
    """Delayed labels should drive the performance snapshot when enough samples exist."""
    monkeypatch.setattr(settings, "delayed_label_recent_window", 2)
    monkeypatch.setattr(settings, "delayed_label_baseline_window", 2)
    monkeypatch.setattr(settings, "performance_drop_threshold", 0.25)
    monkeypatch.setattr(settings, "model_artifact_path", "artifacts/does-not-exist.pkl")

    created_at = datetime.now(tz=timezone.utc)
    delayed_labels = [
        SimpleNamespace(source_dataset="incoming", source_record_id=1, label=1, created_at=created_at - timedelta(seconds=3)),
        SimpleNamespace(source_dataset="incoming", source_record_id=2, label=1, created_at=created_at - timedelta(seconds=2)),
        SimpleNamespace(source_dataset="incoming", source_record_id=3, label=0, created_at=created_at - timedelta(seconds=1)),
        SimpleNamespace(source_dataset="incoming", source_record_id=4, label=0, created_at=created_at),
    ]
    source_records = {
        ("incoming_data", 1): SimpleNamespace(features=[1.0]),
        ("incoming_data", 2): SimpleNamespace(features=[2.0]),
        ("incoming_data", 3): SimpleNamespace(features=[1.0]),
        ("incoming_data", 4): SimpleNamespace(features=[2.0]),
    }

    class FakeResult:
        def __init__(self, items):
            self._items = items

        def scalars(self):
            return self

        def all(self):
            return self._items

    class FakeSession:
        def execute(self, statement):
            return FakeResult(sorted(delayed_labels, key=lambda item: item.created_at, reverse=True))

        def get(self, model, record_id):
            return source_records[(model.__tablename__, record_id)]

    service = DelayedLabelService(db_session=FakeSession())
    snapshot = service.compute_performance_snapshot()

    assert snapshot.sample_size == 4
    assert snapshot.baseline_accuracy == 1.0
    assert snapshot.recent_accuracy == 0.0
    assert snapshot.performance_drift_detected is True