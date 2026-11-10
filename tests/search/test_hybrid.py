"""Tests for hybrid retrieval with server-side RRF and reranking."""
from __future__ import annotations

from types import SimpleNamespace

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

    results = search(
        "tìm kiếm lai",
        qdrant_client=fake,
        embed_query_fn=lambda t: [0.1] * 3072,
        translate_fn=lambda q, lang: "hybrid search",
        rerank_fn=None,
    )

    assert len(fake.query_calls) == 1
    prefetches = fake.query_calls[0]["prefetch"]
    # 2 variants x (dense + sparse) = 4 prefetches
    assert len(prefetches) == 4
    dense_count = sum(1 for p in prefetches if isinstance(p.query, list))
    sparse_count = sum(1 for p in prefetches if isinstance(p.query, SparseVector))
    assert dense_count == 2
    assert sparse_count == 2
    query = fake.query_calls[0]["query"]
    # RRF fusion is the main query over the prefetches (server-side).
    from qdrant_client.models import FusionQuery

    assert isinstance(query, FusionQuery)
    assert query.fusion is not None


def test_translation_prefetch_uses_en_namespace() -> None:
    """The English translation's sparse vector must NOT be in the vi namespace."""
    fake = FakeQdrant(points=[{"id": "p1", "score": 0.9, "payload": make_payload("en", "english chunk")}])

    search(
        "tìm kiếm lai",
        qdrant_client=fake,
        embed_query_fn=lambda t: [0.1] * 3072,
        translate_fn=lambda q, lang: "hybrid search",
        rerank_fn=None,
    )

    prefetches = fake.query_calls[0]["prefetch"]
    sparse = [p for p in prefetches if isinstance(p.query, SparseVector)]
    vi_terms = set(to_vi_indices("tìm kiếm lai"))
    en_terms = set(to_en_indices("hybrid search"))
    sparse_indices = [set(p.query.indices) for p in sparse]
    assert any(s == vi_terms for s in sparse_indices), "original query must use vi namespace"
    assert any(s == en_terms for s in sparse_indices), "translation must use en namespace"


def to_vi_indices(text: str) -> list[int]:
    from app.ingest.sparse import to_sparse_vector

    return to_sparse_vector(text, "vi").indices


def to_en_indices(text: str) -> list[int]:
    from app.ingest.sparse import to_sparse_vector

    return to_sparse_vector(text, "en").indices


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


def test_english_query_gets_vi_accentless_prefetch() -> None:
    """ASCII 'he thong' (detected en) must also prefetch vi-namespace tokens."""
    fake = FakeQdrant(points=[{"id": "p1", "score": 0.9, "payload": make_payload("vi", "hệ thống")}])

    search(
        "he thong",
        qdrant_client=fake,
        embed_query_fn=lambda t: [0.1] * 3072,
        translate_fn=lambda q, lang: None,
        rerank_fn=None,
    )

    prefetches = fake.query_calls[0]["prefetch"]
    sparse = [p for p in prefetches if isinstance(p.query, SparseVector)]
    assert len(sparse) == 2  # en + accentless-vi prefetch
    vi_indices = set(to_vi_indices("he thong"))
    assert any(set(p.query.indices) == vi_indices for p in sparse)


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


def test_rerank_fn_receives_both_queries_and_language_match() -> None:
    fake = FakeQdrant(
        points=[
            {"id": "p1", "score": 0.9, "payload": make_payload("vi", "kết quả tiếng Việt")},
            {"id": "p2", "score": 0.8, "payload": make_payload("en", "english result")},
        ]
    )
    received: dict = {}

    def fake_rerank(original, translated, docs, top_k):
        received["original"] = original
        received["translated"] = translated
        by_lang = {"vi": "tìm kiếm lai", "en": "hybrid search"}
        pairs = []
        for d in docs:
            expected = by_lang[d.payload["language"]]
            pairs.append((d, 0.99 if expected == original or expected == translated else 0.1))
        return pairs

    results = search(
        "tìm kiếm lai",
        qdrant_client=fake,
        embed_query_fn=lambda t: [0.1] * 3072,
        translate_fn=lambda q, lang: "hybrid search",
        rerank_fn=fake_rerank,
        top_k=2,
    )

    assert received["original"] == "tìm kiếm lai"
    assert received["translated"] == "hybrid search"
    assert len(results) == 2
    assert all(r.rerank_score == 0.99 for r in results)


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
