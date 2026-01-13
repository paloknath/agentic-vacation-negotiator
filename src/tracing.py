"""OpenTelemetry tracing configuration and utilities."""

import logging
from contextlib import contextmanager
from functools import wraps
from typing import Any, Callable, Dict, Optional

from opentelemetry import trace
from opentelemetry.exporter.jaeger.thrift import JaegerExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

from src.config import get_settings

logger = logging.getLogger(__name__)

# Global tracer instance
_tracer: Optional[trace.Tracer] = None
_tracer_provider: Optional[TracerProvider] = None


def init_tracing() -> None:
    """Initialize OpenTelemetry tracing with Jaeger exporter.
    
    This should be called once during application startup.
    """
    global _tracer, _tracer_provider
    
    settings = get_settings()
    
    if not settings.otel_enabled:
        logger.info("OpenTelemetry tracing is disabled")
        return
    
    try:
        # Create resource with service information
        resource = Resource.create({
            "service.name": settings.otel_service_name,
            "service.version": "0.1.0",
            "deployment.environment": settings.app_env,
        })
        
        # Create tracer provider
        _tracer_provider = TracerProvider(resource=resource)
        
        # Configure Jaeger exporter
        jaeger_exporter = JaegerExporter(
            collector_endpoint=settings.otel_exporter_jaeger_endpoint,
        )
        
        # Add span processor
        span_processor = BatchSpanProcessor(jaeger_exporter)
        _tracer_provider.add_span_processor(span_processor)
        
        # Set global tracer provider
        trace.set_tracer_provider(_tracer_provider)
        
        # Get tracer instance
        _tracer = trace.get_tracer(__name__)
        
        # Auto-instrument libraries
        FastAPIInstrumentor().instrument()
        HTTPXClientInstrumentor().instrument()
        SQLAlchemyInstrumentor().instrument()
        
        logger.info(
            f"OpenTelemetry tracing initialized successfully\n"
            f"  Service: {settings.otel_service_name}\n"
            f"  Jaeger endpoint: {settings.otel_exporter_jaeger_endpoint}\n"
            f"  Jaeger UI: http://localhost:16686"
        )
        
    except Exception as e:
        logger.error(f"Failed to initialize tracing: {e}", exc_info=True)
        # Don't fail application startup if tracing fails
        _tracer = None
        _tracer_provider = None


def shutdown_tracing() -> None:
    """Shutdown tracing and flush remaining spans."""
    global _tracer_provider
    
    if _tracer_provider:
        try:
            _tracer_provider.shutdown()
            logger.info("OpenTelemetry tracing shutdown successfully")
        except Exception as e:
            logger.error(f"Error shutting down tracing: {e}", exc_info=True)


def get_tracer() -> trace.Tracer:
    """Get the global tracer instance.
    
    Returns:
        Tracer instance or NoOp tracer if tracing is disabled
    """
    if _tracer is None:
        # Return NoOp tracer if tracing not initialized
        return trace.get_tracer(__name__)
    return _tracer


@contextmanager
def trace_span(
    name: str,
    attributes: Optional[Dict[str, Any]] = None,
    kind: trace.SpanKind = trace.SpanKind.INTERNAL,
):
    """Create a traced span context manager.
    
    Args:
        name: Span name
        attributes: Optional span attributes
        kind: Span kind (INTERNAL, CLIENT, SERVER, etc.)
        
    Yields:
        Span instance
        
    Example:
        with trace_span("my_operation", {"param": "value"}):
            # Your code here
            pass
    """
    tracer = get_tracer()
    
    with tracer.start_as_current_span(name, kind=kind) as span:
        if attributes:
            for key, value in attributes.items():
                # Convert value to string if it's not a primitive type
                if isinstance(value, (str, int, float, bool)):
                    span.set_attribute(key, value)
                else:
                    span.set_attribute(key, str(value))
        
        try:
            yield span
        except Exception as e:
            # Record exception in span
            span.record_exception(e)
            span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
            raise


def trace_function(
    name: Optional[str] = None,
    attributes: Optional[Dict[str, Any]] = None,
    kind: trace.SpanKind = trace.SpanKind.INTERNAL,
) -> Callable:
    """Decorator to trace a function.
    
    Args:
        name: Span name (defaults to function name)
        attributes: Optional span attributes
        kind: Span kind
        
    Returns:
        Decorated function
        
    Example:
        @trace_function(attributes={"component": "agent"})
        def my_function(param):
            return result
    """
    def decorator(func: Callable) -> Callable:
        span_name = name or f"{func.__module__}.{func.__name__}"
        
        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            with trace_span(span_name, attributes, kind):
                return func(*args, **kwargs)
        
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            with trace_span(span_name, attributes, kind):
                return await func(*args, **kwargs)
        
        # Return appropriate wrapper based on function type
        import inspect
        if inspect.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator


def add_span_attributes(attributes: Dict[str, Any]) -> None:
    """Add attributes to the current span.
    
    Args:
        attributes: Attributes to add
    """
    current_span = trace.get_current_span()
    if current_span and current_span.is_recording():
        for key, value in attributes.items():
            if isinstance(value, (str, int, float, bool)):
                current_span.set_attribute(key, value)
            else:
                current_span.set_attribute(key, str(value))


def add_span_event(name: str, attributes: Optional[Dict[str, Any]] = None) -> None:
    """Add an event to the current span.
    
    Args:
        name: Event name
        attributes: Optional event attributes
    """
    current_span = trace.get_current_span()
    if current_span and current_span.is_recording():
        current_span.add_event(name, attributes or {})


def record_exception(exception: Exception) -> None:
    """Record an exception in the current span.
    
    Args:
        exception: Exception to record
    """
    current_span = trace.get_current_span()
    if current_span and current_span.is_recording():
        current_span.record_exception(exception)
        current_span.set_status(trace.Status(trace.StatusCode.ERROR, str(exception)))
