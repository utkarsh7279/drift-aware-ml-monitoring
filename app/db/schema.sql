-- Drift-Aware ML Monitoring Schema
-- This SQL mirrors the SQLAlchemy ORM definitions and can be used for direct DB bootstrap.

CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS baseline_data (
    id BIGSERIAL PRIMARY KEY,
    features JSONB NOT NULL,
    embedding VECTOR(8) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS incoming_data (
    id BIGSERIAL PRIMARY KEY,
    features JSONB NOT NULL,
    embedding VECTOR(8) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS model_metrics (
    id BIGSERIAL PRIMARY KEY,
    accuracy DOUBLE PRECISION NOT NULL,
    timestamp TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS drift_logs (
    id BIGSERIAL PRIMARY KEY,
    ks_p_value DOUBLE PRECISION NOT NULL,
    drift_detected BOOLEAN NOT NULL,
    timestamp TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS retraining_logs (
    id BIGSERIAL PRIMARY KEY,
    triggered_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    old_accuracy DOUBLE PRECISION NOT NULL,
    new_accuracy DOUBLE PRECISION NOT NULL
);

CREATE TABLE IF NOT EXISTS delayed_labels (
    id BIGSERIAL PRIMARY KEY,
    source_dataset VARCHAR(32) NOT NULL,
    source_record_id BIGINT NOT NULL,
    label BIGINT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS retraining_jobs (
    id BIGSERIAL PRIMARY KEY,
    status VARCHAR(32) NOT NULL,
    idempotency_key VARCHAR(128),
    triggered_by VARCHAR(128) NOT NULL DEFAULT 'system',
    message VARCHAR(512),
    old_accuracy DOUBLE PRECISION,
    new_accuracy DOUBLE PRECISION,
    dataset_size BIGINT,
    retraining_time_seconds DOUBLE PRECISION,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS quarantine_data (
    id BIGSERIAL PRIMARY KEY,
    dataset VARCHAR(32) NOT NULL,
    features JSONB NOT NULL,
    reason VARCHAR(256) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS api_audit_logs (
    id BIGSERIAL PRIMARY KEY,
    request_id VARCHAR(64) NOT NULL,
    method VARCHAR(16) NOT NULL,
    path VARCHAR(256) NOT NULL,
    status_code BIGINT NOT NULL,
    latency_ms DOUBLE PRECISION NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS model_registry (
    id BIGSERIAL PRIMARY KEY,
    version BIGINT NOT NULL,
    stage VARCHAR(32) NOT NULL DEFAULT 'candidate',
    artifact_path VARCHAR(512) NOT NULL,
    accuracy DOUBLE PRECISION NOT NULL,
    dataset_size BIGINT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS baseline_data_embedding_idx
    ON baseline_data USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);

CREATE INDEX IF NOT EXISTS incoming_data_embedding_idx
    ON incoming_data USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);

CREATE INDEX IF NOT EXISTS retraining_jobs_status_idx
    ON retraining_jobs (status);

CREATE INDEX IF NOT EXISTS retraining_jobs_idempotency_idx
    ON retraining_jobs (idempotency_key);

CREATE INDEX IF NOT EXISTS delayed_labels_created_at_idx
    ON delayed_labels (created_at DESC);
