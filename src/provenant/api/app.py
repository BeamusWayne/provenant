"""The FastAPI application.

Thin assembly: CORS, tracing setup, and the three route groups under ``/api``.
All real work lives in the :class:`~provenant.runtime.Runtime` the routes depend
on, so the HTTP layer stays a translation shell over the durable graph.
"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from provenant import __version__
from provenant.api.routes import audit, health, meta
from provenant.config import get_settings
from provenant.obs.tracing import setup_tracing

__all__ = ["app", "create_app"]

_DESCRIPTION = (
    "The glass-box agent that audits any itemized bill and proves every number "
    "with a cryptographic receipt. The LLM is structurally forbidden from arithmetic."
)


def create_app() -> FastAPI:
    settings = get_settings()
    setup_tracing(settings)
    app = FastAPI(title="Provenant", version=__version__, description=_DESCRIPTION)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.api.cors_origins,
        allow_credentials=False,  # the API is unauthenticated; no cookies -> no credential exposure
        allow_methods=["*"],
        allow_headers=["*"],
    )
    for router in (health.router, meta.router, audit.router):
        app.include_router(router, prefix="/api")
    return app


app = create_app()
