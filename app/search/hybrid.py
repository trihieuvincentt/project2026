"""Hybrid retrieval: dense + sparse prefetches, server-side RRF, reranking."""
from __future__ import annotations

from qdrant_client import models

from app.core.qdrant import COLLECTION_NAME, SPARSE_VECTOR_NAME
from app.ingest.chunk import detect_language
from app.ingest.embed import embed_query
from app.ingest.sparse import to_sparse_vector

RERANK_CANDIDATE_LIMIT = 50


class SearchResult:
    """Hybrid search hit: payload, rrf_score, optional rerank_score, snippet."""

    def __init__(self, payload: dict, rrf_score: float, rerank_score: float | None, snippet: str):
        self.payload = payload
        self.rrf_score = rrf_score
        self.rerank_score = rerank_score
        self.snippet = snippet


def search(
    query: str,
    top_k: int = 10,
    *,
    qdrant_client,
    embed_query_fn=None,
    translate_fn=None,
    rerank_fn=None,
) -> list[SearchResult]:
    """Multilingual hybrid search with server-side RRF fusion.

    1. Detect query language; Vietnamese queries get a Gemini English
       translation so both language pools are searched.
    2. Up to four prefetches (dense + language-aware sparse per variant)
       fused by Qdrant server-side RRF in one Query API call. Each variant's
       sparse vector uses ITS OWN language namespace (the English translation
       tokenizes in the en namespace). ASCII English queries additionally get
       a vi-namespace accent-stripped prefetch so accentless Vietnamese
       ('he thong') matches accented documents ('hệ thống').
    3. Rerank via rerank_fn(original_query, translated_query, docs, top_k) —
       production rerank_hybrid matches query to each candidate's language.
       rerank_fn=None (tests) skips reranking.
    4. Translation failure degrades to the original query only.
    """
    if embed_query_fn is None:
        embed_query_fn = embed_query

    query_lang = detect_language(query)
    translated = None
    if query_lang == "vi" and translate_fn is not None:
        translated = translate_fn(query, query_lang)

    variants: list[tuple[str, str]] = [(query, query_lang)]
    if translated:
        variants.append((translated, "en"))

    prefetches: list[models.Prefetch] = []
    for variant, lang in variants:
        prefetches.append(
            models.Prefetch(
                query=embed_query_fn(variant),
                using="",
                limit=RERANK_CANDIDATE_LIMIT,
            )
        )
        prefetches.append(
            models.Prefetch(
                query=to_sparse_vector(variant, lang),
                using=SPARSE_VECTOR_NAME,
                limit=RERANK_CANDIDATE_LIMIT,
            )
        )

    # Accentless Vietnamese typed without diacritics is detected as 'en';
    # add a vi-namespace prefetch (accent-stripped tokens) so it can still
    # hit accented Vietnamese chunks.
    if query_lang == "en":
        prefetches.append(
            models.Prefetch(
                query=to_sparse_vector(query, "vi"),
                using=SPARSE_VECTOR_NAME,
                limit=RERANK_CANDIDATE_LIMIT,
            )
        )

    response = qdrant_client.query_points(
        collection_name=COLLECTION_NAME,
        prefetch=prefetches,
        # RRF fusion is the main query over the prefetches (query_points has
        # no top-level `fusion` kwarg in qdrant-client >=1.10).
        query=models.FusionQuery(fusion=models.Fusion.RRF),
        limit=RERANK_CANDIDATE_LIMIT,
        with_payload=True,
    )

    scored = sorted(
        response.points,
        key=lambda p: p.score if hasattr(p, "score") else 0.0,
        reverse=True,
    )[:RERANK_CANDIDATE_LIMIT]

    results: list[SearchResult] = [
        SearchResult(
            payload=dict(p.payload or {}),
            rrf_score=float(p.score),
            rerank_score=None,
            snippet=str((p.payload or {}).get("text", ""))[:200],
        )
        for p in scored
    ]

    if rerank_fn is not None and results:
        candidates = [type("C", (), {"payload": r.payload})() for r in results]
        pairs = rerank_fn(query, translated, candidates, top_k)
        by_payload_text = {r.payload.get("text"): r for r in results}
        reranked: list[SearchResult] = []
        for cand, score in pairs:
            base = by_payload_text.get(cand.payload.get("text"))
            if base is None:
                continue
            base.rerank_score = float(score)
            reranked.append(base)
        results = reranked

    results.sort(key=lambda r: (-(r.rerank_score if r.rerank_score is not None else -1), -r.rrf_score))
    return results[:top_k]
