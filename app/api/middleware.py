"""HTTP middleware for request correlation and audit logging."""

from __future__ import annotations

import logging
import time
import uuid

from fastapi import Request
from opentelemetry import trace
from opentelemetry.trace import SpanKind, Status, StatusCode
from starlette.middleware.base import BaseHTTPMiddleware

from app.config import settings
from app.models import APIAuditLog

logger = logging.getLogger(__name__)


class RequestContextMiddleware(BaseHTTPMiddleware):
    """Inject request ids and persist lightweight API audit records."""

    async def dispatch(self, request: Request, call_next):  # type: ignore[override]
        """Attach request id, measure latency, and audit request metadata."""
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        started = time.perf_counter()
        request.state.request_id = request_id
        tracer = trace.get_tracer(__name__)

        with tracer.start_as_current_span("http.request", kind=SpanKind.SERVER) as span:
            span.set_attribute("http.method", request.method)
            span.set_attribute("http.target", request.url.path)
            span.set_attribute("request.id", request_id)

            try:
                response = await call_next(request)
            except Exception as exc:
                span.record_exception(exc)
                span.set_status(Status(StatusCode.ERROR))
                raise

            latency_ms = (time.perf_counter() - started) * 1000
            response.headers["X-Request-ID"] = request_id
            span.set_attribute("http.status_code", response.status_code)
            span.set_attribute("http.latency_ms", latency_ms)

            logger.info(
                "request_completed request_id=%s method=%s path=%s status=%s latency_ms=%.2f",
                request_id,
                request.method,
                request.url.path,
                response.status_code,
                latency_ms,
            )

            if settings.enable_request_audit:
                db_session = None
                try:
                    db_session = request.app.state.session_factory()
                    db_session.add(
                        APIAuditLog(
                            request_id=request_id,
                            method=request.method,
                            path=request.url.path,
                            status_code=response.status_code,
                            latency_ms=latency_ms,
                        )
                    )
                    db_session.commit()
                except Exception:  # pragma: no cover - best-effort audit
                    logger.exception("failed_to_persist_api_audit request_id=%s", request_id)
                finally:
                    if db_session is not None:
                        db_session.close()

            return response
