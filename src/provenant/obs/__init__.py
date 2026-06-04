"""Observability: OpenTelemetry GenAI spans and the faithfulness regression alert."""

from __future__ import annotations

from provenant.obs.tracing import (
    build_on_call,
    record_faithfulness,
    score_faithfulness,
    setup_tracing,
)

__all__ = ["build_on_call", "record_faithfulness", "score_faithfulness", "setup_tracing"]
