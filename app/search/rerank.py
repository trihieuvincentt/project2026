"""Jina reranker integration: real transport, bounded retries, per-language queries."""
from __future__ import annotations

from typing import Callable

import httpx

from app.core.retry import TransientError, with_retries

RERANK_URL = "https://api.jina.ai/v1/rerank"
RERANK_MODEL = "jina-reranker-v3.5"
MAX_CANDIDATES = 50


class RerankError(Exception):
    """Raised when the reranker provider returns a non-transient error."""


def _default_post():
    def post(url: str, headers: dict, json: dict):
        return httpx.post(url, headers=headers, json=json, timeout=15.0)

    return post


def _post_with_retry(post_fn: Callable, headers: dict, body: dict) -> dict:
    """One rerank HTTP call with bounded retries on 429/5xx/timeouts."""

    def call() -> dict:
        try:
            response = post_fn(url=RERANK_URL, headers=headers, json=body)
        except (httpx.TimeoutException, httpx.TransportError) as exc:
            raise TransientError(f"rerank transport error: {exc}") from exc
        try:
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code == 429 or exc.response.status_code >= 500:
                raise TransientError(f"rerank transient error: {exc}") from exc
            raise RerankError(f"reranker provider error: {exc}") from exc
        except RuntimeError as exc:  # fake transports (e.g. HTTP 429)
            if "429" in str(exc) or f"HTTP {exc.args[0] if exc.args else ''}" == "HTTP 429":
                raise TransientError(f"rerank transient error: {exc}") from exc
            raise RerankError(f"reranker provider error: {exc}") from exc
        return response.json()

    return with_retries(call)


def _rerank_call(
    query: str,
    texts: list[str],
    api_key: str | None,
    post_fn: Callable | None,
) -> list[float]:
    """Single rerank request; returns relevance scores aligned with texts."""
    if api_key is None:
        from app.core.config import get_settings

        api_key = get_settings().jina_api_key
    post = post_fn if post_fn is not None else _default_post()
    body = {
        "model": RERANK_MODEL,
        "query": query,
        "documents": [{"text": t} for t in texts],
    }
    data = _post_with_retry(
        post,
        {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        body,
    )
    scores = [0.0] * len(texts)
    for item in data.get("results", []):
        idx = item["index"]
        if 0 <= idx < len(texts):
            scores[idx] = float(item.get("relevance_score", 0.0))
    return scores


def rerank(
    query: str,
    candidates: list,
    top_k: int = 10,
    post_fn: Callable | None = None,
    api_key: str | None = None,
) -> list[tuple]:
    """Re-rank candidates against one query; returns (candidate, score) sorted desc."""
    bounded = candidates[:MAX_CANDIDATES]
    texts = [c.payload.get("text", "") for c in bounded]
    scores = _rerank_call(query, texts, api_key, post_fn)
    pairs = sorted(zip(bounded, scores), key=lambda p: p[1], reverse=True)
    return pairs[:top_k]


def rerank_hybrid(
    original_query: str,
    translated_query: str | None,
    candidates: list,
    top_k: int = 10,
    post_fn: Callable | None = None,
    api_key: str | None = None,
) -> list[tuple]:
    """Language-matched rerank: Vietnamese candidates score against the
    original query, English candidates against the translation (or original
    when no translation exists)."""
    bounded = candidates[:MAX_CANDIDATES]
    vi_group = [c for c in bounded if c.payload.get("language") == "vi"]
    en_group = [c for c in bounded if c.payload.get("language") != "vi"]

    pairs: list[tuple] = []
    if vi_group:
        texts = [c.payload.get("text", "") for c in vi_group]
        scores = _rerank_call(original_query, texts, api_key, post_fn)
        pairs.extend(zip(vi_group, scores))
    if en_group:
        en_query = translated_query or original_query
        texts = [c.payload.get("text", "") for c in en_group]
        scores = _rerank_call(en_query, texts, api_key, post_fn)
        pairs.extend(zip(en_group, scores))

    pairs.sort(key=lambda p: p[1], reverse=True)
    return pairs[:top_k]
