"""FastAPI dependencies — a single shared :class:`Runtime` per process."""

from __future__ import annotations

from functools import lru_cache

from provenant.runtime import Runtime, build_runtime

__all__ = ["get_runtime"]


@lru_cache(maxsize=1)
def get_runtime() -> Runtime:
    return build_runtime()
