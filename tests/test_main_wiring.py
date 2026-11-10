"""Tests for create_app production wiring of search helpers.

The real search function wired into the app must pass the translation and
rerank helpers, otherwise the deployed system silently runs without them
(observed live: rerank scores never present, Vietnamese queries untranslated).
"""
from __future__ import annotations

from unittest.mock import patch


def test_real_search_fn_wires_translation_and_rerank(clean_env, monkeypatch) -> None:
    """_real_search_fn must pass translate_query_to_english and rerank_hybrid."""
    monkeypatch.setenv("QDRANT_URL", "https://example.qdrant.io:6333")
    monkeypatch.setenv("QDRANT_API_KEY", "k")
    monkeypatch.setenv("GEMINI_API_KEY", "g")
    monkeypatch.setenv("JINA_API_KEY", "j")

    from app.main import _real_search_fn

    captured = {}

    def fake_search(query, top_k=10, *, qdrant_client=None, translate_fn=None, rerank_fn=None):
        captured["translate_fn"] = translate_fn
        captured["rerank_fn"] = rerank_fn
        return []

    with patch("app.search.hybrid.search", fake_search):
        run = _real_search_fn(object())
        run("câu hỏi", top_k=5)

    assert captured["translate_fn"] is not None, (
        "production search must wire the Vietnamese->English translation helper"
    )
    assert captured["rerank_fn"] is not None, (
        "production search must wire the Jina rerank helper"
    )
    assert captured["translate_fn"].__name__ == "translate_query_to_english"
    assert captured["rerank_fn"].__name__ == "rerank_hybrid"
