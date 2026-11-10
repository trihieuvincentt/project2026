"""Tests for Qdrant collection management (mocked client)."""
from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from app.core.qdrant import ensure_collection, get_collection_stats, get_qdrant_client


def test_ensure_collection_creates_dense_and_sparse_config() -> None:
    client = MagicMock()
    client.collection_exists.return_value = False

    ensure_collection(client, name="hybrid_docs")

    client.create_collection.assert_called_once()
    _, kwargs = client.create_collection.call_args
    vectors_config = kwargs["vectors_config"]
    sparse_vectors_config = kwargs["sparse_vectors_config"]
    # Dense: 3072-dim COSINE under the default/unnamed vector
    dense = vectors_config[""]
    assert dense.size == 3072
    assert dense.distance.name == "COSINE"
    # Sparse: has IDF modifier
    assert "sparse" in sparse_vectors_config
    assert sparse_vectors_config["sparse"].modifier.name == "IDF"


def test_ensure_collection_idempotent_when_exists() -> None:
    client = MagicMock()
    client.collection_exists.return_value = True

    ensure_collection(client, name="hybrid_docs")

    client.create_collection.assert_not_called()


def test_get_collection_stats_returns_point_and_doc_counts() -> None:
    from types import SimpleNamespace

    client = MagicMock()
    client.count.return_value = SimpleNamespace(count=42)
    records = [
        SimpleNamespace(payload={"doc_id": "a"}),
        SimpleNamespace(payload={"doc_id": "b"}),
        SimpleNamespace(payload={"doc_id": "a"}),
        SimpleNamespace(payload={"doc_id": "c"}),
    ]
    client.scroll.return_value = (records, None)

    points, documents = get_collection_stats(client)

    assert points == 42
    assert documents == 3  # distinct a, b, c


def test_ensure_collection_creates_payload_index_for_doc_id() -> None:
    """Delete-by-filter on doc_id requires a keyword payload index in Qdrant."""
    from qdrant_client import models

    client = MagicMock()
    client.collection_exists.return_value = False

    ensure_collection(client, name="hybrid_docs")

    client.create_payload_index.assert_called_once_with(
        collection_name="hybrid_docs",
        field_name="doc_id",
        field_schema=models.PayloadSchemaType.KEYWORD,
    )


def test_ensure_collection_creates_index_even_when_collection_exists() -> None:
    """Existing collections (created before this fix) must still get the index."""
    client = MagicMock()
    client.collection_exists.return_value = True

    ensure_collection(client, name="hybrid_docs")

    client.create_payload_index.assert_called_once()
    client.create_collection.assert_not_called()


def test_get_qdrant_client_uses_settings() -> None:
    from app.core.config import Settings

    settings = Settings(
        qdrant_url="https://example.qdrant.io:6333",
        qdrant_api_key="k",
        gemini_api_key="g",
        jina_api_key="j",
    )
    client = get_qdrant_client(settings)
    assert client is not None
