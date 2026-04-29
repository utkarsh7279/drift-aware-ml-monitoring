"""Database ORM models for drift monitoring pipeline."""

from datetime import datetime
from enum import Enum
from typing import Any

from pgvector.sqlalchemy import Vector
from sqlalchemy import Boolean, DateTime, Float, Integer, String, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.config import settings
from app.db.base import Base


class BaselineData(Base):
    """Stores baseline feature vectors and embeddings for reference distributions."""

    __tablename__ = "baseline_data"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    features: Mapped[Any] = mapped_column(JSONB, nullable=False)
    embedding: Mapped[list[float]] = mapped_column(Vector(settings.embedding_dim), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class IncomingData(Base):
    """Stores incoming production feature vectors and embeddings."""

    __tablename__ = "incoming_data"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    features: Mapped[Any] = mapped_column(JSONB, nullable=False)
    embedding: Mapped[list[float]] = mapped_column(Vector(settings.embedding_dim), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class ModelMetrics(Base):
    """Stores model performance metrics over time."""

    __tablename__ = "model_metrics"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    accuracy: Mapped[float] = mapped_column(Float, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class DelayedLabel(Base):
    """Stores delayed ground-truth labels for previously ingested records."""

    __tablename__ = "delayed_labels"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    source_dataset: Mapped[str] = mapped_column(String(32), nullable=False)
    source_record_id: Mapped[int] = mapped_column(Integer, nullable=False)
    label: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class DriftLog(Base):
    """Stores statistical drift detection outputs."""

    __tablename__ = "drift_logs"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    ks_p_value: Mapped[float] = mapped_column(Float, nullable=False)
    drift_detected: Mapped[bool] = mapped_column(Boolean, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class RetrainingLog(Base):
    """Stores retraining execution and performance change metadata."""

    __tablename__ = "retraining_logs"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    triggered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    old_accuracy: Mapped[float] = mapped_column(Float, nullable=False)
    new_accuracy: Mapped[float] = mapped_column(Float, nullable=False)


class RetrainingJobStatus(str, Enum):
    """Status values for asynchronous retraining jobs."""

    QUEUED = "queued"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


class RetrainingJob(Base):
    """Tracks lifecycle for asynchronous retraining requests."""

    __tablename__ = "retraining_jobs"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default=RetrainingJobStatus.QUEUED.value)
    idempotency_key: Mapped[Any] = mapped_column(String(128), nullable=True)
    triggered_by: Mapped[str] = mapped_column(String(128), nullable=False, default="system")
    message: Mapped[Any] = mapped_column(String(512), nullable=True)
    old_accuracy: Mapped[Any] = mapped_column(Float, nullable=True)
    new_accuracy: Mapped[Any] = mapped_column(Float, nullable=True)
    dataset_size: Mapped[Any] = mapped_column(Integer, nullable=True)
    retraining_time_seconds: Mapped[Any] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )


class QuarantineData(Base):
    """Stores rejected ingestion payloads that fail data quality checks."""

    __tablename__ = "quarantine_data"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    dataset: Mapped[str] = mapped_column(String(32), nullable=False)
    features: Mapped[Any] = mapped_column(JSONB, nullable=False)
    reason: Mapped[str] = mapped_column(String(256), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class APIAuditLog(Base):
    """Stores API request metadata for operational auditability."""

    __tablename__ = "api_audit_logs"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    request_id: Mapped[str] = mapped_column(String(64), nullable=False)
    method: Mapped[str] = mapped_column(String(16), nullable=False)
    path: Mapped[str] = mapped_column(String(256), nullable=False)
    status_code: Mapped[int] = mapped_column(nullable=False)
    latency_ms: Mapped[float] = mapped_column(Float, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class ModelRegistry(Base):
    """Stores versioned model artifacts and lifecycle metadata."""

    __tablename__ = "model_registry"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    version: Mapped[int] = mapped_column(nullable=False)
    stage: Mapped[str] = mapped_column(String(32), nullable=False, default="candidate")
    artifact_path: Mapped[str] = mapped_column(String(512), nullable=False)
    accuracy: Mapped[float] = mapped_column(Float, nullable=False)
    dataset_size: Mapped[int] = mapped_column(nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
