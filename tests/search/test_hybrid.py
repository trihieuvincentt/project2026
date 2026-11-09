"""Tests for hybrid retrieval with server-side RRF and reranking."""
from __future__ import annotations

from qdrant_client.models import SparseVector

from app.search.hybrid import SearchResult, search


class FakeQdrant:
    """Records query calls; returns canned scored points."""

    def __init__(self, points=None) -> None:
        self.points = points or []
        self.query_calls: list = []

    def query_points(self, **kwargs):
        self.query_calls.append(kwargs)
        return type(
            "QResp",
            (),
            {
                "points": [
                    type(
                        "ScoredPoint",
                        (),
                        {
                            "id": p["id"],
                            "score": p["score"],
                            "payload": p["payload"],
                        },
                    )
                    for p in self.points
                ]
            },
        )()


def make_payload(lang: str, text: str) -> dict:
    return {
        "doc_id": "doc-1",
        "filename": "f.pdf",
        "chunk_index": 0,
        "page": 1,
        "section": None,
        "content_type": "text",
        "language": lang,
        "text": text,
        "image_refs": [],
    }


def test_search_builds_dense_and_sparse_prefetches_per_variant() -> None:
    fake = FakeQdrant(points=[{"id": "p1", "score": 0.9, "payload": make_payload("vi", "kết quả")}])

    def fake_embed_query(text: str) -> list[float]:
        return [0.1] * 3072

    results = search(
        "tìm kiếm lai",
        qdrant_client=fake,
        embed_query_fn=fake_embed_query,
        translate_fn=lambda q, lang: "hybrid search",
        rerank_fn=None,
    )

    assert len(fake.query_calls) == 1
    call = fake.query_calls[0]
    prefetches = call["prefetch"]
    # 2 variants x (dense + sparse) = 4 prefetches
    assert len(prefetches) == 4
    dense_count = sum(1 for p in prefetches if getattr(p, "query", None) is not None and isinstance(getattr(p, "query"), list))
    sparse_count = sum(1 for p in prefetches if isinstance(getattr(p, "query"), SparseVector))
    assert dense_count == 2
    assert sparse_count == 2
    assert call["fusion"] is not None  # server-side RRF


def test_search_translates_vietnamese_and_searches_both_variants() -> None:
    fake = FakeQdrant(points=[{"id": "p1", "score": 0.9, "payload": make_payload("en", "english chunk")}])
    translated: list[str] = []

    def fake_translate(q, lang):
        translated.append(q)
        return "hybrid search"

    results = search(
        "tìm kiếm lai",
        qdrant_client=fake,
        embed_query_fn=lambda t: [0.1] * 3072,
        translate_fn=fake_translate,
        rerank_fn=None,
    )

    assert translated == ["tìm kiếm lai"]
    assert len(results) >= 1


def test_translation_failure_degrades_to_original_query() -> None:
    fake = FakeQdrant(points=[{"id": "p1", "score": 0.9, "payload": make_payload("vi", "kết quả")}])

    def failing_translate(q, lang):
        return None

    results = search(
        "tìm kiếm lai",
        qdrant_client=fake,
        embed_query_fn=lambda t: [0.1] * 3072,
        translate_fn=failing_translate,
        rerank_fn=None,
    )

    # Only one variant (original) x 2 prefetches
    assert len(fake.query_calls[0]["prefetch"]) == 2
    assert len(results) >= 1


def test_rerank_uses_language_matched_query() -> None:
    fake = FakeQdrant(
        points=[
            {"id": "p1", "score": 0.9, "payload": make_payload("vi", "kết quả tiếng Việt")},
            {"id": "p2", "score": 0.8, "payload": make_payload("en", "english result")},
        ]
    )
    rerank_pairs: list[tuple[str, str]] = []

    def fake_rerank(query, docs, top_k):
        for d in docs:
            rerank_pairs.append((d.payload["language"], d.payload["text"]))
        return [(docs[0], 0.99), (docs[1], 0.5)][:top_k]

    results = search(
        "tìm kiếm lai",
        qdrant_client=fake,
        embed_query_fn=lambda t: [0.1] * 3072,
        translate_fn=lambda q, lang: "hybrid search",
        rerank_fn=fake_rerank,
        top_k=2,
    )

    # Vietnamese candidate paired with the original query, English with translation
    assert ("vi", "kết quả tiếng Việt") in rerank_pairs
    assert ("en", "english result") in rerank_pairs
    assert results[0].rerank_score == 0.99


def test_search_returns_snippets_and_scores() -> None:
    fake = FakeQdrant(points=[{"id": "p1", "score": 0.9, "payload": make_payload("vi", "kết quả")}])
    results = search(
        "tìm kiếm",
        qdrant_client=fake,
        embed_query_fn=lambda t: [0.1] * 3072,
        translate_fn=lambda q, lang: None,
        rerank_fn=None,
    )
    r = results[0]
    assert isinstance(r, SearchResult)
    assert r.payload["text"] == "kết quả"
    assert r.rrf_score > 0
    assert r.snippet.startswith("kết quả")
