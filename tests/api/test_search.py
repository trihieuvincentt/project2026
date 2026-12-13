"""Tests for the /api/search HTTP endpoint."""
from __future__ import annotations

import logging

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.search.hybrid import SearchResult


class FakeHybridSearch:
    def __init__(self) -> None:
        self.calls: list = []

    def __call__(self, query: str, top_k: int = 10):
        self.calls.append((query, top_k))
        return [
            SearchResult(
                payload={
                    "doc_id": "d1",
                    "filename": "f.pdf",
                    "chunk_index": 0,
                    "language": "en",
                    "text": "hybrid result text",
                },
                rrf_score=0.9,
                rerank_score=0.95,
                snippet="hybrid result text",
            )
        ]


@pytest.fixture
def search_client(clean_env, monkeypatch):
    monkeypatch.setenv("QDRANT_URL", "https://example.qdrant.io:6333")
    monkeypatch.setenv("QDRANT_API_KEY", "k")
    monkeypatch.setenv("GEMINI_API_KEY", "g")
    monkeypatch.setenv("JINA_API_KEY", "j")

    fake = FakeHybridSearch()
    app = create_app(search_fn=fake, answer_fn=_fake_answer_fn)
    return TestClient(app), fake


def _fake_answer_fn(query: str, results):
    from app.search.answer import AnswerResult

    return AnswerResult(
        answer="Câu trả lời tổng hợp [Nguồn 1]",
        sources=[{"index": 1, "filename": "f.pdf", "text": "hybrid result text", "score": 0.9}],
        model="gemini-3.8-flash",
    )


def test_post_search_returns_results(search_client) -> None:
    client, fake = search_client
    resp = client.post("/api/search", json={"query": "hybrid search", "top_k": 5})

    assert resp.status_code == 200
    body = resp.json()
    assert body["results"][0]["payload"]["text"] == "hybrid result text"
    assert body["results"][0]["rrf_score"] == pytest.approx(0.9)
    assert body["results"][0]["rerank_score"] == pytest.approx(0.95)
    assert body["results"][0]["snippet"].startswith("hybrid result")
    assert body["answer"] == "Câu trả lời tổng hợp [Nguồn 1]"
    assert body["answer_sources"][0]["filename"] == "f.pdf"
    assert body["answer_model"] == "gemini-3.8-flash"
    assert fake.calls == [("hybrid search", 5)]


def test_post_search_defaults_top_k_10(search_client) -> None:
    client, fake = search_client
    resp = client.post("/api/search", json={"query": "hello"})
    assert resp.status_code == 200
    assert fake.calls == [("hello", 10)]


def test_post_search_requires_query(search_client) -> None:
    client, _ = search_client
    resp = client.post("/api/search", json={})
    assert resp.status_code == 422


def test_post_search_rejects_invalid_top_k(search_client) -> None:
    client, _ = search_client
    resp = client.post("/api/search", json={"query": "x", "top_k": 0})
    assert resp.status_code == 422
    resp = client.post("/api/search", json={"query": "x", "top_k": 1000})
    assert resp.status_code == 422


def test_search_provider_error_returns_503(clean_env, monkeypatch) -> None:
    monkeypatch.setenv("QDRANT_URL", "https://example.qdrant.io:6333")
    monkeypatch.setenv("QDRANT_API_KEY", "k")
    monkeypatch.setenv("GEMINI_API_KEY", "g")
    monkeypatch.setenv("JINA_API_KEY", "j")

    def failing_search(query, top_k=10):
        raise RuntimeError("qdrant down")

    app = create_app(search_fn=failing_search, answer_fn=_fake_answer_fn)
    client = TestClient(app)
    resp = client.post("/api/search", json={"query": "x"})
    assert resp.status_code == 503
    assert "qdrant down" in resp.json()["detail"]


def test_search_without_answer_fn_still_returns_results(clean_env, monkeypatch) -> None:
    """Answer generation is optional: search must work with it disabled."""
    monkeypatch.setenv("QDRANT_URL", "https://example.qdrant.io:6333")
    monkeypatch.setenv("QDRANT_API_KEY", "k")
    monkeypatch.setenv("GEMINI_API_KEY", "g")
    monkeypatch.setenv("JINA_API_KEY", "j")

    app = create_app(search_fn=FakeHybridSearch(), answer_fn=False)
    client = TestClient(app)
    resp = client.post("/api/search", json={"query": "x"})
    assert resp.status_code == 200
    body = resp.json()
    assert len(body["results"]) == 1
    assert body["answer"] is None


def test_answer_generation_failure_is_logged_and_returns_results(clean_env, monkeypatch, caplog) -> None:
    monkeypatch.setenv("QDRANT_URL", "https://example.qdrant.io:6333")
    monkeypatch.setenv("QDRANT_API_KEY", "k")
    monkeypatch.setenv("GEMINI_API_KEY", "g")
    monkeypatch.setenv("JINA_API_KEY", "j")

    def failing_answer(query, results):
        raise RuntimeError("Gemini quota exhausted")

    app = create_app(search_fn=FakeHybridSearch(), answer_fn=failing_answer)
    client = TestClient(app)
    with caplog.at_level(logging.ERROR, logger="app.api.search"):
        resp = client.post("/api/search", json={"query": "x"})

    assert resp.status_code == 200
    assert resp.json()["answer"].startswith("Xin lỗi, hệ thống")
    assert len(resp.json()["results"]) == 1
    assert "Answer generation failed" in caplog.text
    assert "Gemini quota exhausted" in caplog.text
