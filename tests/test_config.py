"""Tests for application settings loaded from environment variables."""
from __future__ import annotations

import pytest

from app.core.config import Settings, get_settings


def test_settings_load_required_keys(clean_env, monkeypatch) -> None:
    """All four credentials must load from the environment."""
    monkeypatch.setenv("QDRANT_URL", "https://example.qdrant.io:6333")
    monkeypatch.setenv("QDRANT_API_KEY", "qdrant-key")
    monkeypatch.setenv("GEMINI_API_KEY", "gemini-key")
    monkeypatch.setenv("JINA_API_KEY", "jina-key")

    settings = Settings()

    assert settings.qdrant_url == "https://example.qdrant.io:6333"
    assert settings.qdrant_api_key == "qdrant-key"
    assert settings.gemini_api_key == "gemini-key"
    assert settings.jina_api_key == "jina-key"


@pytest.mark.parametrize(
    "missing",
    ["QDRANT_URL", "QDRANT_API_KEY", "GEMINI_API_KEY", "JINA_API_KEY"],
)
def test_missing_key_raises_clear_error(clean_env, monkeypatch, missing) -> None:
    """A missing required key must produce a validation error naming the key."""
    values = {
        "QDRANT_URL": "https://example.qdrant.io:6333",
        "QDRANT_API_KEY": "qdrant-key",
        "GEMINI_API_KEY": "gemini-key",
        "JINA_API_KEY": "jina-key",
    }
    del values[missing]
    for key, value in values.items():
        monkeypatch.setenv(key, value)

    with pytest.raises(Exception) as exc_info:
        Settings(_env_file=None)  # do not read .env; env vars only

    assert missing.lower() in str(exc_info.value).lower()


def test_get_settings_returns_settings(clean_env, monkeypatch) -> None:
    """get_settings() returns a populated Settings instance."""
    monkeypatch.setenv("QDRANT_URL", "https://example.qdrant.io:6333")
    monkeypatch.setenv("QDRANT_API_KEY", "qdrant-key")
    monkeypatch.setenv("GEMINI_API_KEY", "gemini-key")
    monkeypatch.setenv("JINA_API_KEY", "jina-key")

    get_settings.cache_clear()  # lru_cache must not leak between tests
    settings = get_settings()

    assert isinstance(settings, Settings)
    assert settings.gemini_api_key == "gemini-key"
