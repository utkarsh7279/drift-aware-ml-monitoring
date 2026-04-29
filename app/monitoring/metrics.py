"""Prometheus metric definitions and update helpers."""

from prometheus_client import Counter, Gauge

DRIFT_SCORE = Gauge("drift_score", "Composite drift score derived from current data snapshots.")
KS_P_VALUE = Gauge("ks_p_value", "K-S test p-value comparing baseline and incoming data.")
ACCURACY = Gauge("accuracy", "Latest model accuracy observed in model_metrics.")
DELAYED_LABEL_BASELINE_ACCURACY = Gauge(
    "delayed_label_baseline_accuracy",
    "Baseline-window accuracy computed from delayed labels.",
)
DELAYED_LABEL_RECENT_ACCURACY = Gauge(
    "delayed_label_recent_accuracy",
    "Recent-window accuracy computed from delayed labels.",
)
DELAYED_LABEL_ACCURACY_DROP = Gauge(
    "delayed_label_accuracy_drop",
    "Accuracy drop between delayed-label baseline and recent windows.",
)
DELAYED_LABEL_SAMPLE_SIZE = Gauge(
    "delayed_label_sample_size",
    "Number of delayed labels considered for the latest performance snapshot.",
)
RETRAINING_TRIGGER_COUNT = Gauge(
    "retraining_trigger_count",
    "Total retraining events recorded in retraining_logs.",
)
DATA_VOLUME = Gauge("data_volume", "Total data rows available for drift and training analysis.")
FEATURE_DRIFT_KS_P_VALUE = Gauge(
    "feature_drift_ks_p_value",
    "Per-feature K-S p-value between baseline and incoming distributions.",
    ["feature_index"],
)
FEATURE_DRIFT_MEAN_DELTA = Gauge(
    "feature_drift_mean_delta",
    "Per-feature mean delta (incoming minus baseline).",
    ["feature_index"],
)
FEATURE_DRIFT_DETECTED = Gauge(
    "feature_drift_detected",
    "Per-feature drift detection flag (1 for drift, 0 otherwise).",
    ["feature_index"],
)
