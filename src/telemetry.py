"""OpenTelemetry scaffolding. Activated by setting OTEL_ENDPOINT env var."""

import os


def setup_tracing(service_name: str):
    otel_endpoint = os.getenv("OTEL_ENDPOINT")
    if not otel_endpoint:
        return None

    try:
        from opentelemetry import trace
        from opentelemetry.exporter.otlp.proto.http.trace_exporter import (
            OTLPSpanExporter,
        )
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import BatchSpanProcessor

        provider = TracerProvider()
        exporter = OTLPSpanExporter(endpoint=otel_endpoint)
        provider.add_span_processor(BatchSpanProcessor(exporter))
        trace.set_tracer_provider(provider)

        try:
            from opentelemetry.instrumentation.fastapi import (
                FastAPIInstrumentor,
            )

            return FastAPIInstrumentor
        except ImportError:
            return None
    except ImportError:
        from loguru import logger

        logger.warning(
            "OpenTelemetry packages not installed. "
            "Install opentelemetry-api, opentelemetry-sdk, "
            "opentelemetry-exporter-otlp, "
            "opentelemetry-instrumentation-fastapi"
        )
        return None
