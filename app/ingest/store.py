"""Persist and remove chunk points in the Qdrant hybrid collection."""
from __future__ import annotations

import uuid as uuid_mod

from qdrant_client import QdrantClient, models

from app.core.identity import chunk_id, document_id, image_page_from_ref, image_point_id
from app.core.qdrant import SPARSE_VECTOR_NAME
from app.ingest.caption import CaptionedImage
from app.ingest.chunk import Chunk


def _make_point_struct(chunk: Chunk, dense: list[float], sparse) -> models.PointStruct:
    """Build a PointStruct with deterministic ID and full payload."""
    return models.PointStruct(
        id=str(chunk.id),
        vector={
            "": dense,
            SPARSE_VECTOR_NAME: sparse.as_named_tuple()
            if hasattr(sparse, "as_named_tuple")
            else sparse,
        },
        payload={
            "doc_id": str(chunk.doc_id),
            "filename": None,  # filled by upsert_chunks (needs filename)
            "chunk_index": chunk.chunk_index,
            "page": chunk.page,
            "section": chunk.section,
            "content_type": chunk.content_type,
            "language": chunk.language,
            "text": chunk.text,
            "image_refs": chunk.image_refs,
            "topic": chunk.topic,
            "subtopic": chunk.subtopic,
            "formula_latex": chunk.formula_latex,
            "formula_description": chunk.formula_description,
            "conditions": chunk.conditions,
            "symbols": chunk.symbols,
        },
    )


def upsert_chunks(
    client: QdrantClient,
    collection_name: str,
    chunks: list[Chunk],
    dense_vectors: list[list[float]],
    sparse_vectors: list,
    filename: str | None = None,
) -> int:
    """Upsert chunk points with deterministic IDs; returns number of points."""
    if len(chunks) != len(dense_vectors) or len(chunks) != len(sparse_vectors):
        raise ValueError("chunks, dense_vectors, sparse_vectors must align")

    points: list[models.PointStruct] = []
    for chunk, dense, sparse in zip(chunks, dense_vectors, sparse_vectors):
        point = models.PointStruct(
            id=str(chunk.id),
            vector={
                "": dense,
                SPARSE_VECTOR_NAME: sparse,
            },
            payload={
                "doc_id": str(chunk.doc_id),
                "filename": filename or "",
                "chunk_index": chunk.chunk_index,
                "page": chunk.page,
                "section": chunk.section,
                "content_type": chunk.content_type,
                "language": chunk.language,
                "text": chunk.text,
                "image_refs": chunk.image_refs,
                "topic": chunk.topic,
                "subtopic": chunk.subtopic,
                "formula_latex": chunk.formula_latex,
                "formula_description": chunk.formula_description,
                "conditions": chunk.conditions,
                "symbols": chunk.symbols,
            },
        )
        points.append(point)

    client.upsert(collection_name=collection_name, points=points)
    return len(points)


def upsert_image_points(
    client: QdrantClient,
    collection_name: str,
    doc_id: uuid_mod.UUID,
    images: list[CaptionedImage],
    dense_vectors: list[list[float]],
    sparse_vectors: list,
    filename: str,
    language: str,
) -> int:
    """Upsert one Qdrant point per captioned image; returns number of points."""
    if len(images) != len(dense_vectors) or len(images) != len(sparse_vectors):
        raise ValueError("images, dense_vectors, sparse_vectors must align")

    points: list[models.PointStruct] = []
    for img, dense, sparse in zip(images, dense_vectors, sparse_vectors):
        page = image_page_from_ref(img.ref)
        points.append(
            models.PointStruct(
                id=str(image_point_id(doc_id, img.ref)),
                vector={
                    "": dense,
                    SPARSE_VECTOR_NAME: sparse,
                },
                payload={
                    "doc_id": str(doc_id),
                    "filename": filename,
                    "chunk_index": -1,
                    "page": page,
                    "section": None,
                    "content_type": "image",
                    "language": language,
                    "text": img.caption,
                    "image_refs": [],
                    "image_ref": img.ref,
                    "caption": img.caption,
                },
            )
        )

    client.upsert(collection_name=collection_name, points=points)
    return len(points)


def delete_document(client: QdrantClient, collection_name: str, doc_id: uuid_mod.UUID) -> None:
    """Delete all points belonging to doc_id via a payload filter."""
    client.delete(
        collection_name=collection_name,
        points_selector=models.FilterSelector(
            filter=models.Filter(
                must=[
                    models.FieldCondition(
                        key="doc_id",
                        match=models.MatchValue(value=str(doc_id)),
                    )
                ]
            )
        ),
    )
