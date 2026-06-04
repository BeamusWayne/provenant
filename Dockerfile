# syntax=docker/dockerfile:1
# --- Builder: resolve + install into a venv with uv (reproducible via uv.lock) ---
FROM ghcr.io/astral-sh/uv:python3.11-bookworm-slim AS builder
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy
WORKDIR /app

# Install dependencies first (cached) using only the lockfiles, then the project.
COPY pyproject.toml uv.lock README.md ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-install-project --no-dev
COPY src ./src
COPY evals ./evals
RUN --mount=type=cache,target=/root/.cache/uv uv sync --frozen --no-dev

# --- Runtime: slim image with just the venv + source ---
FROM python:3.11-slim-bookworm AS runtime
WORKDIR /app
COPY --from=builder /app /app
ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PROVENANT_API__HOST=0.0.0.0 \
    PROVENANT_DB__URL=sqlite:///./data/runtime/provenant.db

RUN useradd --create-home app && mkdir -p /app/data/runtime && chown -R app /app
USER app
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=4s --start-period=5s --retries=3 \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://localhost:8000/api/healthz').status==200 else 1)"
CMD ["uvicorn", "provenant.api.app:app", "--host", "0.0.0.0", "--port", "8000"]
