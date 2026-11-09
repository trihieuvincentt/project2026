"""Tests for the /api/health endpoint."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient


class StubQdrantService:
    """Test double for the Qdrant health dependency."""

    def __init__(self, points_count: int = 0, documents_count: int = 0) -> None:
        self.points_count = points_count
        self.documents_count = documents_count


@pytest.fixture
def client(clean_env, monkeypatch):
    """App factory client with a stubbed Qdrant service."""
    monkeypatch.setenv("QDRANT_URL", "https://example.qdrant.io:6333")
    monkeypatch.setenv("QDRANT_API_KEY", "qdrant-key")
    monkeypatch.setenv("GEMINI_API_KEY", "gemini-key")
    monkeypatch.setenv("JINA_API_KEY", "jina-key")

    from app.core.health import QdrantHealthDependency
    from app.main import create_app

    stub = StubQdrantService(points_count=42, documents_count=3)
    app = create_app(qdrant_health=QdrantHealthDependency.from_counts(
        points_count=stub.points_count, documents_count=stub.documents_count
    ))
    return TestClient(app)


def test_health_returns_stable_schema(client) -> None:
    response = client.get("/api/health")

    assert response.status_code == 200
    body = response.json()
    assert set(body.keys()) == {"status", "points_count", "documents_count"}
    assert body["status"] == "ok"
    assert body["points_count"] == 42
    assert body["documents_count"] == 3


def test_health_reports_zero_counts_initially(clean_env, monkeypatch) -> None:
    """A fresh deployment reports zero points and documents."""
    monkeypatch.setenv("QDRANT_URL", "https://example.qdrant.io:6333")
    monkeypatch.setenv("QDRANT_API_KEY", "qdrant-key")
    monkeypatch.setenv("GEMINI_API_KEY", "gemini-key")
    monkeypatch.setenv("JINA_API_KEY", "jina-key")

    from app.core.health import QdrantHealthDependency
    from app.main import create_app

    app = create_app()
    with TestClient(app) as c:
        response = c.get("/api/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["points_count"] == 0
    assert body["documents_count"] == 0
