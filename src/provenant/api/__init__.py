"""HTTP layer: FastAPI app, SSE streaming, and view serialization."""

from __future__ import annotations

from provenant.api.app import app, create_app

__all__ = ["app", "create_app"]
