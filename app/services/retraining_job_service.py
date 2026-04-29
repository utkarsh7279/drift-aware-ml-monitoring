"""Asynchronous orchestration for retraining jobs."""

from __future__ import annotations

import logging
from concurrent.futures import ThreadPoolExecutor

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.schemas.pipeline import RetrainingJobCreateResponse, RetrainingJobStatusResponse
from app.config import settings
from app.db.session import SessionLocal
from app.models import RetrainingJob, RetrainingJobStatus
from app.services.retrain_service import RetrainService

logger = logging.getLogger(__name__)

_EXECUTOR = ThreadPoolExecutor(max_workers=settings.max_retraining_workers)


class RetrainingJobService:
    """Creates and tracks asynchronous retraining job execution."""

    def __init__(self, db_session: Session) -> None:
        """Initialize with request-scoped database session."""
        self._db_session = db_session

    def create_job(self, idempotency_key: str | None, triggered_by: str) -> RetrainingJobCreateResponse:
        """Queue a retraining job, reusing existing jobs for idempotency keys."""
        if idempotency_key:
            statement = select(RetrainingJob).where(RetrainingJob.idempotency_key == idempotency_key)
            existing_job = self._db_session.execute(statement).scalars().first()
            if existing_job is not None:
                return RetrainingJobCreateResponse(
                    job_id=existing_job.id,
                    status=existing_job.status,
                    message="Existing job reused for provided idempotency key.",
                )

        job = RetrainingJob(
            status=RetrainingJobStatus.QUEUED.value,
            idempotency_key=idempotency_key,
            triggered_by=triggered_by,
            message="Job queued for background execution.",
        )
        self._db_session.add(job)
        self._db_session.commit()
        self._db_session.refresh(job)

        _EXECUTOR.submit(self._run_job, job.id)

        return RetrainingJobCreateResponse(
            job_id=job.id,
            status=job.status,
            message=job.message or "Job queued.",
        )

    def get_job_status(self, job_id: int) -> RetrainingJobStatusResponse | None:
        """Read a retraining job state by id."""
        job = self._db_session.get(RetrainingJob, job_id)
        if job is None:
            return None

        return RetrainingJobStatusResponse(
            job_id=job.id,
            status=job.status,
            message=job.message,
            old_accuracy=job.old_accuracy,
            new_accuracy=job.new_accuracy,
            dataset_size=job.dataset_size,
            retraining_time_seconds=job.retraining_time_seconds,
            created_at=job.created_at,
            updated_at=job.updated_at,
        )

    def _run_job(self, job_id: int) -> None:
        """Execute retraining in a background worker and update job status."""
        db_session = SessionLocal()
        try:
            job = db_session.get(RetrainingJob, job_id)
            if job is None:
                return

            job.status = RetrainingJobStatus.RUNNING.value
            job.message = "Retraining started."
            db_session.commit()

            retrain_result = RetrainService(db_session=db_session).trigger_manual_retraining()

            job.status = (
                RetrainingJobStatus.SUCCEEDED.value if retrain_result.triggered else RetrainingJobStatus.FAILED.value
            )
            job.message = retrain_result.message
            job.old_accuracy = retrain_result.old_accuracy
            job.new_accuracy = retrain_result.new_accuracy
            job.dataset_size = retrain_result.dataset_size
            job.retraining_time_seconds = retrain_result.retraining_time_seconds
            db_session.commit()
        except Exception as exc:  # pragma: no cover - async failure fallback
            logger.exception("retraining_job_failed job_id=%s", job_id)
            failed_job = db_session.get(RetrainingJob, job_id)
            if failed_job is not None:
                failed_job.status = RetrainingJobStatus.FAILED.value
                failed_job.message = f"Retraining failed: {exc}"
                db_session.commit()
        finally:
            db_session.close()
