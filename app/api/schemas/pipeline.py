"""Typed request/response schemas for pipeline endpoints."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class FeatureDriftDiagnostic(BaseModel):
    """Per-feature drift summary."""

    feature_index: int = Field(description="Zero-based feature position in the aligned vector.")
    ks_p_value: float = Field(description="K-S p-value for the individual feature.")
    drift_detected: bool = Field(description="Whether this feature shows drift.")
    baseline_mean: float = Field(description="Mean feature value in baseline data.")
    incoming_mean: float = Field(description="Mean feature value in incoming data.")
    mean_delta: float = Field(description="Difference between incoming and baseline means.")


class IngestRequest(BaseModel):
    """Payload for ingesting new feature vectors."""

    dataset: Literal["baseline", "incoming"] = Field(
        default="incoming",
        description="Target dataset bucket where records are stored.",
    )
    features: list[list[float]] = Field(
        default_factory=list,
        min_length=1,
        description="List of feature vectors to ingest.",
    )


class IngestResponse(BaseModel):
    """Response after ingesting incoming data."""

    dataset: Literal["baseline", "incoming"] = Field(
        description="Dataset bucket that received the new records."
    )
    records_ingested: int = Field(description="Number of records ingested.")
    total_baseline_records: int = Field(description="Current baseline record count.")
    total_incoming_records: int = Field(description="Current incoming record count.")
    timestamp: datetime = Field(description="Ingestion processing timestamp.")


class DriftResponse(BaseModel):
    """Current drift and performance status."""

    ks_p_value: float = Field(description="K-S test p-value for baseline vs incoming data.")
    drift_detected: bool = Field(description="Flag for statistical or embedding drift.")
    embedding_drift_score: float = Field(description="Embedding distribution drift score.")
    performance_drift_detected: bool = Field(description="Flag for model performance degradation.")
    feature_drift_diagnostics: list[FeatureDriftDiagnostic] = Field(
        default_factory=list,
        description="Per-feature statistical drift diagnostics.",
    )


class RetrainResponse(BaseModel):
    """Response for retraining trigger actions."""

    triggered: bool = Field(description="Whether retraining workflow was started.")
    message: str = Field(description="Result message for the retraining request.")
    retraining_time_seconds: float = Field(description="Wall-clock retraining duration in seconds.")
    dataset_size: int = Field(description="Number of samples used during retraining.")
    old_accuracy: float = Field(description="Accuracy before retraining.")
    new_accuracy: float = Field(description="Accuracy after retraining.")


class DelayedLabelRequest(BaseModel):
    """Payload for a delayed ground-truth label."""

    source_dataset: Literal["baseline", "incoming"] = Field(
        description="Dataset bucket that owns the labeled record."
    )
    source_record_id: int = Field(description="Primary key of the labeled record.")
    label: int = Field(ge=0, le=1, description="Binary ground-truth label.")


class DelayedLabelResponse(BaseModel):
    """Response after storing a delayed label."""

    label_id: int = Field(description="Unique delayed label identifier.")
    source_dataset: Literal["baseline", "incoming"] = Field(description="Source dataset bucket.")
    source_record_id: int = Field(description="Primary key of the labeled record.")
    label: int = Field(description="Stored ground-truth label.")
    model_prediction: int = Field(description="Prediction generated when the label was recorded.")
    created_at: datetime = Field(description="Label ingestion timestamp.")


class DelayedLabelPerformanceResponse(BaseModel):
    """Windowed accuracy snapshot derived from delayed labels."""

    sample_size: int = Field(description="Number of delayed labels used for the snapshot.")
    baseline_accuracy: float = Field(description="Older-window accuracy used as reference.")
    recent_accuracy: float = Field(description="Most recent-window accuracy.")
    accuracy_drop: float = Field(description="Reference accuracy minus recent accuracy.")
    performance_drift_detected: bool = Field(description="Whether the accuracy drop crosses threshold.")


class RetrainingJobCreateResponse(BaseModel):
    """Response after creating an asynchronous retraining job."""

    job_id: int = Field(description="Unique retraining job identifier.")
    status: str = Field(description="Current job status.")
    message: str = Field(description="Queueing result message.")


class RetrainingJobStatusResponse(BaseModel):
    """Detailed response for an asynchronous retraining job state."""

    job_id: int = Field(description="Unique retraining job identifier.")
    status: str = Field(description="Current job status.")
    message: str | None = Field(description="Execution status message.")
    old_accuracy: float | None = Field(description="Accuracy before retraining.")
    new_accuracy: float | None = Field(description="Accuracy after retraining.")
    dataset_size: int | None = Field(description="Number of samples used in retraining.")
    retraining_time_seconds: float | None = Field(description="Total retraining runtime in seconds.")
    created_at: datetime = Field(description="Timestamp when the job was created.")
    updated_at: datetime = Field(description="Timestamp when the job state was last updated.")


class ModelVersionResponse(BaseModel):
    """Latest model registry snapshot response."""

    version: int = Field(description="Registered model version.")
    stage: str = Field(description="Model lifecycle stage.")
    artifact_path: str = Field(description="Artifact storage path.")
    accuracy: float = Field(description="Evaluation accuracy for this model version.")
    dataset_size: int = Field(description="Training dataset size used for this model version.")
    created_at: datetime = Field(description="Model registration timestamp.")
