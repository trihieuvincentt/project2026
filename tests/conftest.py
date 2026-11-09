"""Shared pytest fixtures for the hybrid search retrieval service."""
from __future__ import annotations

import pytest


@pytest.fixture
def clean_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """Remove all service credentials from the environment."""
    for key in (
        "QDRANT_URL",
        "QDRANT_API_KEY",
        "GEMINI_API_KEY",
        "JINA_API_KEY",
    ):
        monkeypatch.delenv(key, raising=False)
