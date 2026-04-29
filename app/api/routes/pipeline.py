"""Pipeline contract endpoints for ingest, drift checks, and retraining."""

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status

from app.api.dependencies import (
    get_data_service,
    get_drift_service,
    get_model_registry_service,
    get_retrain_service,
    get_retraining_job_service,
)
from app.api.schemas.pipeline import (
    DriftResponse,
    IngestRequest,
    IngestResponse,
    ModelVersionResponse,
    RetrainResponse,
    RetrainingJobCreateResponse,
    RetrainingJobStatusResponse,
)
from app.api.security import require_api_key
from app.services.data_service import DataService
from app.services.drift_service import DriftService
from app.services.model_registry_service import ModelRegistryService
from app.services.retrain_service import RetrainService
from app.services.retraining_job_service import RetrainingJobService

router = APIRouter()


@router.post("/ingest", response_model=IngestResponse, summary="Ingest new data")
def ingest_data(
    payload: IngestRequest,
    _authorized: None = Depends(require_api_key),
    data_service: DataService = Depends(get_data_service),
) -> IngestResponse:
    """Validate and accept incoming data records.

    This endpoint delegates ingestion orchestration to the data service.
    """
    return data_service.ingest(payload)


@router.get("/drift", response_model=DriftResponse, summary="Get drift metrics")
def get_drift_metrics(
    drift_service: DriftService = Depends(get_drift_service),
) -> DriftResponse:
    """Return current drift metrics snapshot.

    This endpoint delegates drift metric retrieval to the drift service.
    """
    return drift_service.get_current_drift_metrics()


@router.post(
    "/retrain",
    response_model=RetrainingJobCreateResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Queue retraining job",
)
def trigger_retraining(
    request: Request,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    _authorized: None = Depends(require_api_key),
    retraining_job_service: RetrainingJobService = Depends(get_retraining_job_service),
) -> RetrainingJobCreateResponse:
    """Queue retraining as an asynchronous background job.

    Use Idempotency-Key to avoid creating duplicate retraining jobs.
    """
    request_id = getattr(request.state, "request_id", "unknown")
    return retraining_job_service.create_job(
        idempotency_key=idempotency_key,
        triggered_by=request_id,
    )


@router.get("/retrain/{job_id}", response_model=RetrainingJobStatusResponse, summary="Get retraining job status")
def get_retraining_status(
    job_id: int,
    _authorized: None = Depends(require_api_key),
    retraining_job_service: RetrainingJobService = Depends(get_retraining_job_service),
) -> RetrainingJobStatusResponse:
    """Fetch asynchronous retraining job status by id."""
    job_status = retraining_job_service.get_job_status(job_id=job_id)
    if job_status is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Retraining job not found.")
    return job_status


@router.post("/retrain/sync", response_model=RetrainResponse, summary="Trigger synchronous retraining")
def trigger_retraining_sync(
    _authorized: None = Depends(require_api_key),
    retrain_service: RetrainService = Depends(get_retrain_service),
) -> RetrainResponse:
    """Run retraining synchronously for local debugging workflows."""
    return retrain_service.trigger_manual_retraining()


@router.get("/models/latest", response_model=ModelVersionResponse, summary="Get latest registered model")
def get_latest_model(
    model_registry_service: ModelRegistryService = Depends(get_model_registry_service),
) -> ModelVersionResponse:
    """Return metadata for the latest registered model version."""
    latest_model = model_registry_service.get_latest_model()
    if latest_model is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No model versions registered yet.")
    return latest_model
