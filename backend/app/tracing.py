from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter

from .config import settings

# Without Dynatrace credentials, spans go to OpenTelemetry's built-in no-op tracer.
if settings.dt_otlp_endpoint and settings.dt_api_token:
    provider = TracerProvider(resource=Resource.create({"service.name": settings.otel_service_name}))
    provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(
        endpoint=settings.dt_otlp_endpoint.rstrip("/") + "/v1/traces",
        headers={"Authorization": f"Api-Token {settings.dt_api_token}"},
    )))
    trace.set_tracer_provider(provider)

tracer = trace.get_tracer("insurance-chatbot")
