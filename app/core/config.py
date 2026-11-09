"""Application settings loaded from environment variables and .env."""
from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Service credentials and runtime configuration.

    All four provider keys are required: the service cannot start without
    access to Qdrant Cloud, Gemini embeddings, or the Jina reranker.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    qdrant_url: str = Field(..., description="Qdrant Cloud cluster URL")
    qdrant_api_key: str = Field(..., description="Qdrant Cloud API key")
    gemini_api_key: str = Field(..., description="Google Gemini API key")
    jina_api_key: str = Field(..., description="Jina reranker API key")


@lru_cache
def get_settings() -> Settings:
    """Return the process-wide Settings instance (cached)."""
    return Settings()
