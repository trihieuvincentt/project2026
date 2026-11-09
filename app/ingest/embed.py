"""Gemini document embeddings with batching, retries, and response validation."""
from __future__ import annotations

from google import genai
from google.genai import types

from app.core.config import get_settings
from app.core.retry import TransientError, with_retries

MODEL_NAME = "gemini-embedding-001"
EMBED_DIM = 3072


def _default_client():
    settings = get_settings()
    return genai.Client(api_key=settings.gemini_api_key)


def _embed_batch(client, batch: list[str], task_type: str) -> list[list[float]]:
    """One provider call with bounded retries on transient failures."""

    def call():
        try:
            return client.models.embed_content(
                model=MODEL_NAME,
                contents=batch,
                config=types.EmbedContentConfig(task_type=task_type),
            )
        except TimeoutError as exc:
            raise TransientError(f"embedding timeout: {exc}") from exc
        except ConnectionError as exc:
            raise TransientError(f"embedding connection error: {exc}") from exc

    response = with_retries(call)

    embeddings = list(response.embeddings) if response.embeddings else []
    if len(embeddings) != len(batch):
        raise ValueError(
            f"Embedding response count mismatch: expected {len(batch)}, got {len(embeddings)}"
        )
    vectors = []
    for emb in embeddings:
        values = list(emb.values)
        if len(values) != EMBED_DIM:
            raise ValueError(
                f"Embedding dimension mismatch: expected {EMBED_DIM}, got {len(values)}"
            )
        vectors.append(values)
    return vectors


def embed_documents(
    texts: list[str],
    client=None,
    batch_size: int = 100,
) -> list[list[float]]:
    """Embed documents with gemini-embedding-001 (RETRIEVAL_DOCUMENT, 3072-dim).

    Batches capped around `batch_size` (default 100); validates response count
    and dimensions. Client injectable for tests.
    """
    if client is None:
        client = _default_client()

    vectors: list[list[float]] = []
    for start in range(0, len(texts), batch_size):
        batch = texts[start : start + batch_size]
        vectors.extend(_embed_batch(client, batch, "RETRIEVAL_DOCUMENT"))
    return vectors


def embed_query(text: str, client=None) -> list[float]:
    """Embed a search query (RETRIEVAL_QUERY task type)."""
    if client is None:
        client = _default_client()
    vectors = _embed_batch(client, [text], "RETRIEVAL_QUERY")
    return vectors[0]
