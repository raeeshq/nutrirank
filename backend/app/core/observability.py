from collections.abc import Iterator
from contextlib import contextmanager

from langfuse import Langfuse
from opentelemetry.instrumentation.anthropic import AnthropicInstrumentor

from app.core.config import settings


@contextmanager
def observability() -> Iterator[None]:
    """Send traces to Langfuse while the app runs, and flush them on shutdown.

    The Langfuse client must be created before instrumenting Anthropic: it
    registers the OpenTelemetry tracer provider that the instrumentor uses.
    """
    langfuse = Langfuse(
        public_key=settings.langfuse.public_key,
        secret_key=settings.langfuse.secret_key.get_secret_value(),
        base_url=settings.langfuse.base_url,
        environment=settings.environment,
    )
    AnthropicInstrumentor().instrument()
    try:
        yield
    finally:
        langfuse.shutdown()
