"""Tests for Jina reranker client with stubbed HTTP."""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from app.search.rerank import rerank


class FakeScoredPoint:
    def __init__(self, text: str, language: str) -> None:
        self.payload = {"text": text, "language": language}
        self.score = 0.5


class FakeResponse:
    def __init__(self, results, status=200) -> None:
        self._results = results
        self.status_code = status

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")

    def json(self):
        return {"results": self._results}


def test_rerank_calls_jina_and_returns_sorted_pairs() -> None:
    docs = [FakeScoredPoint("a text", "vi"), FakeScoredPoint("b text", "en")]

    def fake_post(url, headers, json):
        assert json["model"] == "jina-reranker-v3.5"
        return FakeResponse(
            [
                {"index": 1, "relevance_score": 0.9},
                {"index": 0, "relevance_score": 0.4},
            ]
        )

    pairs = rerank("query", docs, top_k=2, post_fn=fake_post)
    assert pairs[0][0] is docs[1]
    assert pairs[0][1] == 0.9
    assert pairs[1][1] == 0.4


def test_rerank_caps_candidates_at_50() -> None:
    docs = [FakeScoredPoint(f"t{i}", "en") for i in range(80)]
    seen: list = []

    def fake_post(url, headers, json):
        seen.append(json["documents"])
        return FakeResponse([{"index": i, "relevance_score": 0.1} for i in range(len(json["documents"]))])

    rerank("query", docs, top_k=10, post_fn=fake_post)
    assert len(seen[0]) == 50  # bounded


def test_rerank_provider_error_raises_typed() -> None:
    from app.search.rerank import RerankError

    def failing_post(url, headers, json):
        return FakeResponse([], status=429)

    with pytest.raises(RerankError):
        rerank("query", [FakeScoredPoint("a", "en")], top_k=5, post_fn=failing_post)
