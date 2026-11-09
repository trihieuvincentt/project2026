"""Jina reranker integration."""
from __future__ import annotations

import json
from typing import Callable, List

from qdrant_client.models import ScoredPoint


class RerankError(Exception):
    """Raised when the reranker provider returns a non-transient error."""


def rerank(
    query: str,
    candidates: List[ScoredPoint],
    top_k: int = 10,
    post_fn: Callable | None = None,
    model: str = "jina-reranker-v3.5",
) -> list[tuple]:
    """Re-rank search candidates using the Jina reranker.

    Args:
        query: the original search query string.
        candidates: scored points from a hybrid search; each must have
            `payload` dict with at least `language` and `text` keys.
        top_k: requested number of results to return after re-ranking.
        post_fn: callable(post_args) simulating http.post(url, headers, json).
            Must return a response-like object with `.json()` returning
            {"results": [{"index": i, "relevance_score": f}, ...]}.
        model: reranker model name (default jina-reranker-v3.5).

    Returns:
        list of (candidate, rerank_score) tuples sorted by relevance,
        capped at top_k.

    Raises:
        RerankError: if the provider returns a non-retryable error.
    """
    max_candidates = min(len(candidates), 50)
    documents = [
        {"title": c.payload.get("text", ""), "text": c.payload.get("text", "")}
        for c in candidates[:max_candidates]
    ]

    if post_fn is None:
        # deterministic fallback: keep original order, capped scores
        return [(candidates[i], 1.0 / (i + 1)) for i in range(min(top_k, len(candidates)))]

    try:
        response = post_fn(
            url="https://api.jina.ai/v1/rerank",
            headers={"Authorization": "Bearer dummy", "Content-Type": "application/json"},
            json={"model": model, "query": query, "documents": documents},
        )
        response.raise_for_status()  # HTTP 4xx/5xx -> RuntimeError
        data = response.json()
    except RuntimeError as exc:  # post_fn raised (e.g., 429)
        raise RerankError(f"Reranker provider error: {exc}") from exc

    results = data.get("results", [])
    scored: list[tuple] = []
    for r in results:
        idx = r["index"]
        rel = r.get("relevance_score", 0.0)
        if 0 <= idx < len(candidates):
            scored.append((candidates[idx], rel))

    scored.sort(key=lambda x: x[1], reverse=True)
    return scored[:top_k]