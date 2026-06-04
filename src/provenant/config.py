"""Typed, environment-driven configuration.

Settings are nested and read from ``PROVENANT_<group>__<field>`` env vars (see
``.env.example``). Every default is chosen so that an out-of-the-box
``provenant`` runs fully offline: the ``replay`` LLM provider needs no API key,
the ``local`` retriever needs no Qdrant, the ``console`` exporter needs no
Langfuse, and SQLite needs no Postgres. Production turns each knob outward.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class LLMSettings(BaseModel):
    model: str = Field(
        default="replay",
        description="LiteLLM model id, or 'replay' for the deterministic offline stub.",
    )
    temperature: float = 0.0
    session_budget_usd: float = 0.50
    max_tokens_per_session: int = 200_000
    request_timeout_s: float = 60.0


class ReceiptSettings(BaseModel):
    signing_key: str | None = Field(
        default=None, description="Hex-encoded HMAC key; ephemeral per-process if unset."
    )


class DBSettings(BaseModel):
    url: str = "sqlite:///./data/runtime/provenant.db"


class RetrievalSettings(BaseModel):
    backend: Literal["local", "qdrant"] = "local"
    qdrant_url: str | None = None
    top_k_candidates: int = 50
    top_k_final: int = 5


class ObsSettings(BaseModel):
    exporter: Literal["console", "langfuse", "otlp"] = "console"
    capture_message_content: bool = Field(
        default=False,
        description="Gate raw prompt/response content in spans behind a PII flag.",
    )
    faithfulness_alert_threshold: float = 0.98


class RulesSettings(BaseModel):
    packs: list[str] = Field(default_factory=lambda: ["universal", "medical_ncci"])
    reconciliation_tolerance_usd: str = "0.005"


class APISettings(BaseModel):
    host: str = "0.0.0.0"  # bind-all is intended inside the container
    port: int = 8000
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173"])
    max_upload_bytes: int = 8 * 1024 * 1024


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="PROVENANT_",
        env_nested_delimiter="__",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    environment: Literal["local", "test", "production"] = "local"
    llm: LLMSettings = Field(default_factory=LLMSettings)
    receipts: ReceiptSettings = Field(default_factory=ReceiptSettings)
    db: DBSettings = Field(default_factory=DBSettings)
    retrieval: RetrievalSettings = Field(default_factory=RetrievalSettings)
    obs: ObsSettings = Field(default_factory=ObsSettings)
    rules: RulesSettings = Field(default_factory=RulesSettings)
    api: APISettings = Field(default_factory=APISettings)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
