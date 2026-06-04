"""Liveness / readiness."""

from __future__ import annotations

from fastapi import APIRouter

from provenant import __version__

router = APIRouter(tags=["health"])


@router.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok", "service": "provenant", "version": __version__}
