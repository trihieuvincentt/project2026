"""Tests for Jina reranker: transport, retry, and language-matched queries."""
from __future__ import annotations

import pytest

from app.search.rerank import RerankError, rerank, rerank_hybrid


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


def test_rerank_sends_api_key_and_model() -> None:
    docs = [FakeScoredPoint("a text", "vi"), FakeScoredPoint("b text", "en")]
    captured: dict = {}

    def fake_post(url, headers, json):
        captured.update({"url": url, "headers": headers, "json": json})
        return FakeResponse(
            [
                {"index": 1, "relevance_score": 0.9},
                {"index": 0, "relevance_score": 0.4},
            ]
        )

    pairs = rerank("query", docs, top_k=2, post_fn=fake_post, api_key="test-key")

    assert captured["json"]["model"] == "jina-reranker-v3.5"
    assert captured["headers"]["Authorization"] == "Bearer test-key"
    assert pairs[0][0] is docs[1]
    assert pairs[0][1] == 0.9


def test_rerank_caps_candidates_at_50() -> None:
    docs = [FakeScoredPoint(f"t{i}", "en") for i in range(80)]
    seen: list = []

    def fake_post(url, headers, json):
        seen.append(json["documents"])
        return FakeResponse(
            [{"index": i, "relevance_score": 0.1} for i in range(len(json["documents"]))]
        )

    rerank("query", docs, top_k=10, post_fn=fake_post, api_key="k")
    assert len(seen[0]) == 50  # bounded


def test_rerank_retries_transient_then_permanent() -> None:
    docs = [FakeScoredPoint("a", "en")]
    calls = {"n": 0}

    def flaky_post(url, headers, json):
        calls["n"] += 1
        if calls["n"] < 3:
            return FakeResponse([], status=429)  # transient
        return FakeResponse([{"index": 0, "relevance_score": 0.7}])

    pairs = rerank("query", docs, top_k=5, post_fn=flaky_post, api_key="k")
    assert calls["n"] == 3
    assert pairs[0][1] == 0.7

    def permanent_post(url, headers, json):
        return FakeResponse([], status=401)  # permanent

    with pytest.raises(RerankError):
        rerank("query", docs, top_k=5, post_fn=permanent_post, api_key="k")


def test_rerank_hybrid_matches_query_to_candidate_language() -> None:
    docs = [
        FakeScoredPoint("kết quả tiếng Việt", "vi"),
        FakeScoredPoint("english result", "en"),
    ]
    queries_seen: list[str] = []

    def fake_post(url, headers, json):
        queries_seen.append(json["query"])
        idx = 0 if json["query"] == "tìm kiếm lai" else 1
        return FakeResponse([{"index": 0, "relevance_score": 0.9}])

    pairs = rerank_hybrid(
        "tìm kiếm lai",
        "hybrid search",
        docs,
        top_k=2,
        post_fn=fake_post,
        api_key="k",
    )

    # Vietnamese candidate ranked with the original query, English with the translation
    assert queries_seen == ["tìm kiếm lai", "hybrid search"]
    assert len(pairs) == 2
    texts = [p[0].payload["text"] for p in pairs]
    assert set(texts) == {"kết quả tiếng Việt", "english result"}


def test_rerank_hybrid_without_translation_uses_original_for_all() -> None:
    docs = [FakeScoredPoint("english only", "en")]

    def fake_post(url, headers, json):
        assert json["query"] == "english query"
        return FakeResponse([{"index": 0, "relevance_score": 0.9}])

    pairs = rerank_hybrid("english query", None, docs, top_k=1, post_fn=fake_post, api_key="k")
    assert pairs[0][0] is docs[0]
