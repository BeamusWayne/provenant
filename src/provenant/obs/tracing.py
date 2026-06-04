"""Observability: OpenTelemetry GenAI spans + the faithfulness regression alert.

Two things matter for the "enterprise-grade" claim beyond merely emitting spans:

1. **GenAI semantic conventions.** Every model call becomes a span with
   ``gen_ai.*`` attributes (system, model, token usage) plus Provenant's cost
   attribution. Raw prompt/response content is gated behind a PII flag.
2. **A closed loop.** :func:`score_faithfulness` turns a verification into a
   numeric "did every shown number stay receipt-backed" score, and
   :func:`record_faithfulness` raises a regression alert when it dips below the
   configured threshold — observability feeding an eval signal, not just logging.

The exporter is configurable (console / Langfuse / OTLP). The default is a no-op
processor so the core install and tests stay quiet and dependency-free.
"""

from __future__ import annotations

from collections.abc import Sequence

import structlog
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider

from provenant.config import Settings
from provenant.guardrails import scrub_pii
from provenant.llm.base import Completion, Message
from provenant.llm.budget import SessionBudget
from provenant.verify.verifier import VerificationReport

__all__ = [
    "build_on_call",
    "record_faithfulness",
    "score_faithfulness",
    "setup_tracing",
]

_log = structlog.get_logger("provenant")
_configured = False


def setup_tracing(settings: Settings) -> None:
    """Install a global TracerProvider once. Exporter wiring is best-effort."""
    global _configured
    if _configured:
        return
    provider = TracerProvider()
    _maybe_attach_exporter(provider, settings)
    trace.set_tracer_provider(provider)
    _configured = True


def _maybe_attach_exporter(provider: TracerProvider, settings: Settings) -> None:
    exporter = settings.obs.exporter
    if exporter == "otlp":
        try:
            from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
            from opentelemetry.sdk.trace.export import BatchSpanProcessor

            provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
        except ImportError:  # pragma: no cover - optional extra
            _log.warning("otlp_exporter_unavailable", hint="install the 'obs' extra")
    # "console" and "langfuse" intentionally fall through to a quiet no-op provider
    # here; Langfuse is wired via its own SDK callback in deployments that enable it.


def _vendor(model: str) -> str:
    return model.split("/", 1)[0] if "/" in model else model


def build_on_call(settings: Settings):  # type: ignore[no-untyped-def]
    """Return an ``on_call`` hook that records a GenAI span + structured log per call."""
    setup_tracing(settings)
    tracer = trace.get_tracer("provenant.llm")
    capture = settings.obs.capture_message_content

    def _on_call(
        messages: Sequence[Message], completion: Completion, budget: SessionBudget
    ) -> None:
        span = tracer.start_span("chat")
        try:
            span.set_attribute("gen_ai.operation.name", "chat")
            span.set_attribute("gen_ai.system", _vendor(completion.model))
            span.set_attribute("gen_ai.request.model", completion.model)
            span.set_attribute("gen_ai.usage.input_tokens", completion.usage.prompt_tokens)
            span.set_attribute("gen_ai.usage.output_tokens", completion.usage.completion_tokens)
            span.set_attribute("provenant.cost_usd", float(completion.usage.cost_usd))
            span.set_attribute("provenant.budget.remaining_usd", float(budget.remaining_usd))
            if capture:
                # Even with content capture on, redact PII before it lands in a span.
                span.set_attribute("gen_ai.completion", scrub_pii(completion.text)[0])
        finally:
            span.end()
        _log.info(
            "llm_call",
            model=completion.model,
            input_tokens=completion.usage.prompt_tokens,
            output_tokens=completion.usage.completion_tokens,
            cost_usd=str(completion.usage.cost_usd),
            remaining_usd=str(budget.remaining_usd),
        )

    return _on_call


def score_faithfulness(verification: VerificationReport) -> float:
    """Fraction of findings whose numbers stayed receipt-backed (1.0 == all clean)."""
    if not verification.book_intact:
        return 0.0
    total = len(verification.verdicts)
    if total == 0:
        return 1.0
    return (total - len(verification.quarantined)) / total


def record_faithfulness(score: float, *, threshold: float) -> bool:
    """Emit the numeric-faithfulness score as an OTel span; return True if it tripped
    the regression alert (score below ``threshold``)."""
    tracer = trace.get_tracer("provenant.eval")
    span = tracer.start_span("numeric_faithfulness")
    alert = score < threshold
    try:
        span.set_attribute("provenant.faithfulness", score)
        span.set_attribute("provenant.faithfulness.threshold", threshold)
        span.set_attribute("provenant.faithfulness.alert", alert)
    finally:
        span.end()
    if alert:
        _log.warning("faithfulness_regression", score=score, threshold=threshold)
    return alert
