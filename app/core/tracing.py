"""OpenTelemetry tracing bootstrap for the API service."""

from __future__ import annotations

import logging

from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, ConsoleSpanExporter

from app.config import settings
from app.core.constants import SERVICE_VERSION

logger = logging.getLogger(__name__)
_TRACING_CONFIGURED = False


def configure_tracing() -> None:
    """Configure a process-wide tracer provider and export pipeline."""
    global _TRACING_CONFIGURED
    if _TRACING_CONFIGURED or not settings.enable_otel_tracing:
        return

    resource = Resource.create(
        {
            "service.name": settings.otel_service_name,
            "service.version": SERVICE_VERSION,
            "deployment.environment": settings.app_env,
        }
    )
    provider = TracerProvider(resource=resource)

    if settings.otel_exporter_otlp_endpoint:
        exporter = OTLPSpanExporter(endpoint=settings.otel_exporter_otlp_endpoint)
        logger.info("configured_otlp_tracing endpoint=%s", settings.otel_exporter_otlp_endpoint)
    else:
        exporter = ConsoleSpanExporter()
        logger.info("configured_console_tracing fallback=true")

    provider.add_span_processor(BatchSpanProcessor(exporter))
    trace.set_tracer_provider(provider)
    _TRACING_CONFIGURED = True