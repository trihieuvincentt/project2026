"""Qdrant Cloud client factory, collection management, and stats."""
from __future__ import annotations

from qdrant_client import QdrantClient, models

from app.core.config import Settings

COLLECTION_NAME = "hybrid_docs"
DENSE_DIM = 3072
SPARSE_VECTOR_NAME = "sparse"


def get_qdrant_client(settings: Settings) -> QdrantClient:
    """Create a Qdrant Cloud client from settings."""
    return QdrantClient(url=settings.qdrant_url, api_key=settings.qdrant_api_key)


def ensure_collection(client: QdrantClient, name: str = COLLECTION_NAME) -> None:
    """Idempotently create the hybrid collection (dense 3072 COSINE + sparse IDF)
    and the doc_id keyword payload index (required for delete-by-filter)."""
    if not client.collection_exists(name):
        client.create_collection(
            collection_name=name,
            vectors_config={
                "": models.VectorParams(size=DENSE_DIM, distance=models.Distance.COSINE),
            },
            sparse_vectors_config={
                SPARSE_VECTOR_NAME: models.SparseVectorParams(
                    modifier=models.Modifier.IDF,
                ),
            },
        )
    # create_payload_index is idempotent — runs even for pre-existing
    # collections created before this index existed.
    client.create_payload_index(
        collection_name=name,
        field_name="doc_id",
        field_schema=models.PayloadSchemaType.KEYWORD,
    )


def get_collection_stats(client: QdrantClient, name: str = COLLECTION_NAME) -> tuple[int, int]:
    """Return (points_count, distinct documents_count) for the collection."""
    points = client.count(collection_name=name, exact=True).count
    doc_ids: set[str] = set()
    offset = None
    while True:
        records, offset = client.scroll(
            collection_name=name,
            with_payload=["doc_id"],
            limit=256,
            offset=offset,
        )
        for record in records:
            payload = getattr(record, "payload", None) or {}
            doc_id = payload.get("doc_id")
            if doc_id:
                doc_ids.add(doc_id)
        if offset is None:
            break
    return points, len(doc_ids)
