# Drift-Aware ML Monitoring & Retraining Pipeline

Production-grade Python project for continuous model monitoring, drift detection, automated retraining, and vector index maintenance.

## Project Goal

This repository implements an end-to-end system that:

- Ingests baseline and incoming feature data
- Stores embeddings in PostgreSQL with pgvector
- Detects drift using:
  - K-S statistical test
  - Embedding drift score (cosine distance of mean embeddings)
  - Performance drift from accuracy history
- Triggers retraining workflows and logs before/after model performance
- Accepts delayed labels and uses them for label-based performance monitoring and retraining
- Exposes Prometheus metrics and pre-provisioned Grafana dashboards
- Secures sensitive endpoints using API-key authentication
- Queues retraining asynchronously with job status tracking
- Persists model versions in a lightweight model registry
- Quarantines invalid ingestion records for data quality control
- Captures request audit logs with correlation IDs
- Exports OpenTelemetry traces when configured

## Tech Stack

- Language: Python
- API: FastAPI
- Database: PostgreSQL + pgvector
- ML: scikit-learn, numpy, scipy
- Monitoring: Prometheus
- Visualization: Grafana
- Containerization: Docker
- Deployment: Docker Compose (local), cloud-ready container architecture

## Repository Structure

```text
/app
  /api
  /services
  /models
  /db
  /monitoring
/tests
/docker
/grafana
/prometheus
/data/sample
/docs/images
```

## Architecture Overview

- API layer handles ingest, drift checks, retraining triggers, and metrics endpoint.
- Service layer encapsulates business logic:
  - data_service.py: ingest + embedding persistence
  - drift_service.py: K-S, embedding drift, and performance drift checks
  - retrain_service.py: model retraining + artifact save + reindex + logging
  - retraining_job_service.py: async retraining orchestration + idempotency support
  - delayed_label_service.py: delayed-label storage and performance evaluation
  - model_registry_service.py: latest model metadata lookup
  - metrics_service.py: Prometheus gauge refresh and exposition
- Database layer uses SQLAlchemy models and pgvector columns.
- Monitoring layer exposes metrics to Prometheus and dashboards in Grafana.

## Drift Detection Logic

### 1) Statistical Drift (K-S Test)

- Uses scipy.stats.ks_2samp
- Compares flattened baseline vs incoming feature distributions
- Drift condition:

$$p\_value < KS\_P\_VALUE\_THRESHOLD$$

### 2) Embedding Drift

- Generates fixed-size embeddings per record
- Computes cosine similarity between baseline mean embedding and incoming mean embedding
- Drift score:

$$embedding\_drift\_score = 1 - cosine\_similarity(\mu\_{baseline}, \mu\_{incoming})$$

- Drift condition:

$$embedding\_drift\_score > EMBEDDING\_DRIFT\_THRESHOLD$$

### 3) Performance Drift

- Uses delayed labels when enough labeled samples are available, otherwise falls back to accuracy history from model_metrics
- Compares recent window accuracy against historical baseline window accuracy
- Drift condition:

$$baseline\_mean - recent\_mean > PERFORMANCE\_DROP\_THRESHOLD$$

### 4) Per-Feature Drift Diagnostics

- Compares aligned feature positions across baseline and incoming samples
- Returns a diagnostic object for each feature index with:
  - K-S p-value
  - baseline mean
  - incoming mean
  - mean delta
- The drift response includes these feature-level outputs in `feature_diagnostics`.

## Database Schema

Tables:

- baseline_data: id, features, embedding, created_at
- incoming_data: id, features, embedding, created_at
- model_metrics: id, accuracy, timestamp
- delayed_labels: id, source_dataset, source_record_id, label, created_at
- drift_logs: id, ks_p_value, drift_detected, timestamp
- retraining_logs: id, triggered_at, old_accuracy, new_accuracy
- retraining_jobs: id, status, idempotency_key, triggered_by, timing and result metadata
- model_registry: versioned model artifacts and lifecycle metadata
- quarantine_data: invalid rows rejected during ingestion with reason
- api_audit_logs: request-level API audit events with latency and request_id

Schema sources:

- app/db/schema.sql
- docker/init.sql

## Configuration

Environment template: .env.example

Important keys:

- DATABASE_HOST, DATABASE_PORT, DATABASE_NAME, DATABASE_USER, DATABASE_PASSWORD
- EMBEDDING_DIM
- KS_P_VALUE_THRESHOLD
- EMBEDDING_DRIFT_THRESHOLD
- PERFORMANCE_DROP_THRESHOLD
- MIN_DRIFT_SAMPLE_SIZE
- DRIFT_SAMPLE_LIMIT
- PERFORMANCE_RECENT_WINDOW
- PERFORMANCE_BASELINE_WINDOW
- MODEL_ARTIFACT_PATH
- REINDEX_ON_RETRAIN
- APP_API_KEY
- MAX_RETRAINING_WORKERS
- MIN_FEATURE_VALUE
- MAX_FEATURE_VALUE
- ENABLE_REQUEST_AUDIT
- ENABLE_OTEL_TRACING
- OTEL_SERVICE_NAME
- OTEL_EXPORTER_OTLP_ENDPOINT

## Run Locally with Docker Compose

1. Copy environment template:

```bash
cp .env.example .env
```

2. Start services:

```bash
docker compose up --build
```

3. Open services:

- API docs: http://localhost:8000/docs
- Prometheus: http://localhost:9090
- Alertmanager: http://localhost:9093
- Grafana: http://localhost:3000

Grafana default credentials are configured through environment values in docker-compose.yml.

### One-Command Local Ops

Use the helper scripts for repeatable local deployment and checks:

```bash
./scripts/deploy_local.sh
./scripts/smoke_test.sh
```

Expose API and Grafana publicly for free using temporary Cloudflare quick tunnels:

```bash
./scripts/expose_tunnel.sh
```

To stop tunnels:

```bash
docker rm -f drift_api_tunnel drift_grafana_tunnel
```

### Stable Free Public Endpoints (Cloudflare Named Tunnel)

For stable hostnames (not rotating quick-tunnel URLs), create Cloudflare Named Tunnels and set these values in `.env`:

- `CLOUDFLARE_API_TUNNEL_TOKEN`
- `CLOUDFLARE_GRAFANA_TUNNEL_TOKEN`
- `CLOUDFLARE_API_HOSTNAME`
- `CLOUDFLARE_GRAFANA_HOSTNAME`

Then run:

```bash
./scripts/expose_stable_cloudflare.sh
./scripts/verify_stable_endpoints.sh
```

To stop stable tunnels:

```bash
./scripts/stop_stable_cloudflare.sh
```

## API Endpoints

### POST /ingest

Ingest records into baseline or incoming dataset and persist embeddings.

Requires header: `X-API-Key: <APP_API_KEY>`

Example request:

```bash
curl -X POST http://localhost:8000/ingest \
  -H "X-API-Key: change-me" \
  -H "Content-Type: application/json" \
  -d '{
    "dataset": "baseline",
    "features": [
      [0.12, 0.08, 0.41, 0.32, 0.25],
      [0.15, 0.11, 0.38, 0.30, 0.21]
    ]
  }'
```

### GET /drift

Returns current drift metrics and logs drift summary.

Example request:

```bash
curl http://localhost:8000/drift
```

### POST /retrain

Queues asynchronous retraining with idempotency support.

Requires header: `X-API-Key: <APP_API_KEY>`

Example request:

```bash
curl -X POST http://localhost:8000/retrain
  -H "X-API-Key: change-me" \
  -H "Idempotency-Key: retrain-2026-04-26-001"
```

### GET /retrain/{job_id}

Returns asynchronous retraining job status.

Requires header: `X-API-Key: <APP_API_KEY>`

### POST /retrain/sync

Runs synchronous retraining for local debugging.

Requires header: `X-API-Key: <APP_API_KEY>`

### POST /labels/delayed

Stores a delayed ground-truth label for a previously ingested record.

Requires header: `X-API-Key: <APP_API_KEY>`

### GET /labels/performance

Returns a delayed-label accuracy snapshot with recent and baseline window comparisons.

### GET /models/latest

Returns latest registered model version metadata.

### GET /metrics

Returns Prometheus metrics exposition text.

Example request:

```bash
curl http://localhost:8000/metrics
```

## Prometheus Metrics Exposed

- drift_score
- ks_p_value
- accuracy
- delayed_label_baseline_accuracy
- delayed_label_recent_accuracy
- delayed_label_accuracy_drop
- delayed_label_sample_size
- feature_drift_ks_p_value{feature_index="..."}
- feature_drift_mean_delta{feature_index="..."}
- feature_drift_detected{feature_index="..."}
- retraining_trigger_count
- data_volume

The drift endpoint now also returns `feature_diagnostics`, which provides feature-level p-values and mean shifts for the aligned feature positions.

OpenTelemetry tracing is enabled through `ENABLE_OTEL_TRACING` and exports to the configured OTLP HTTP endpoint when `OTEL_EXPORTER_OTLP_ENDPOINT` is set. If no endpoint is provided, spans are emitted through the console exporter for local debugging.

Prometheus scrape config is in prometheus/prometheus.yml.

Alert rules are defined in prometheus/alerts.yml and routed through alertmanager/alertmanager.yml.

## Grafana Dashboards

Provisioned dashboards:

- grafana/dashboards/drift-overview.json
- grafana/dashboards/retraining-events.json

Provisioning config:

- grafana/provisioning/datasources/datasource.yml
- grafana/provisioning/dashboards/dashboards.yml

## Example Datasets

Sample CSV files are included for quick experiments:

- data/sample/baseline_sample.csv
- data/sample/incoming_sample.csv

## Screenshot Placeholders

Add screenshots under docs/images using:

- grafana-overview.png
- grafana-retraining-events.png
- api-swagger.png

README image placeholders:

![Grafana Overview Placeholder](docs/images/grafana-overview.png)
![Grafana Retraining Events Placeholder](docs/images/grafana-retraining-events.png)
![API Swagger Placeholder](docs/images/api-swagger.png)

## Cloud-Ready Notes

This project is deployment-ready with containerized services and environment-driven configuration.

For cloud deployments, typical adaptations include:

- Managed PostgreSQL (with pgvector support)
- Managed Prometheus/Grafana stack or observability platform
- Container orchestration (Kubernetes, ECS, Cloud Run, or similar)
- Secret management for database and admin credentials

### Render Deployment

The repository now includes a `render.yaml` manifest for deploying the web app on Render.
It exposes a mobile-responsive landing page at `/`, API health at `/health`, and the Swagger UI at `/docs`.

If you need uninterrupted 24/7 availability, use an always-on hosting plan for the web service and database.
Free hosting tiers may pause when idle depending on the provider.

## Test and Validation

Quick syntax validation:

```bash
python3 -m compileall app
```

Run tests:

```bash
pytest -q
```

You can also validate dashboard JSON:

```bash
python3 -m json.tool grafana/dashboards/drift-overview.json >/dev/null
python3 -m json.tool grafana/dashboards/retraining-events.json >/dev/null
```

## CI

Automated CI is included in `.github/workflows/ci.yml` and runs:

- dependency install
- Python compile checks
- Grafana JSON validation
- pytest suite

## Automatic image builds (CI)

This repository contains a GitHub Actions workflow that builds a Docker image and publishes it to GitHub Container Registry (GHCR) on each push to `main`.

After a push, the image will be available at `ghcr.io/<your-gh-user>/drift-aware-ml-monitoring:<commit-sha>`.

Deploying the image to a managed host (examples):

- Render (Image deploy): create a new Web Service, choose "Docker image", and supply the GHCR image reference above. Attach a managed Postgres and set the `DATABASE_*` env vars.
- Fly.io: install `flyctl`, run `fly launch --image ghcr.io/<your-gh-user>/drift-aware-ml-monitoring:<commit-sha>`, create a Postgres via `fly postgres create`, and set envs as described.
- Google Cloud Run: push image to `gcr.io/<project>/...` (workflow can be extended) and deploy with `gcloud run deploy`.

Notes on always-on availability: free tiers typically scale-to-zero when idle. To guarantee immediate availability at all times, pick an always-on plan or set minimum instances if the provider supports it.

