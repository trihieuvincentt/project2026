"""Tests for upsert/delete of chunk points in Qdrant (mocked client)."""
from __future__ import annotations

from unittest.mock import MagicMock

import pytest
import uuid as uuid_mod

from app.core.identity import document_id
from app.ingest.chunk import Chunk
from app.ingest.store import delete_document, upsert_chunks


def make_chunk(filename: str, index: int, language: str = "en") -> Chunk:
    doc_id = document_id(filename)
    return Chunk(
        id=uuid_mod.uuid5(doc_id, str(index)),
        doc_id=doc_id,
        chunk_index=index,
        text=f"text {index}",
        page=index,
        section=None,
        content_type="text",
        language=language,
        image_refs=[],
    )


def test_upsert_chunks_uses_deterministic_point_ids_and_payload() -> None:
    client = MagicMock()
    chunks = [make_chunk("f.pdf", 0), make_chunk("f.pdf", 1)]
    dense = [[0.1] * 3072, [0.2] * 3072]
    from qdrant_client.models import SparseVector

    sparse = [SparseVector(indices=[1], values=[1.0]), SparseVector(indices=[2], values=[1.0])]

    count = upsert_chunks(client, "hybrid_docs", chunks, dense, sparse, filename="f.pdf")

    assert count == 2
    client.upsert.assert_called_once()
    _, kwargs = client.upsert.call_args
    points = kwargs["points"]
    assert [p.id for p in points] == [str(chunks[0].id), str(chunks[1].id)]
    payload0 = points[0].payload
    assert payload0["doc_id"] == str(chunks[0].doc_id)
    assert payload0["filename"] == "f.pdf"
    assert payload0["chunk_index"] == 0
    assert payload0["language"] in {"en", "vi", "unknown"}
    assert payload0["text"] == "text 0"
    assert "image_refs" in payload0
    assert "content_type" in payload0


def test_delete_document_filters_by_doc_id() -> None:
    client = MagicMock()
    doc_id = document_id("f.pdf")

    delete_document(client, "hybrid_docs", doc_id)

    client.delete.assert_called_once()
    _, kwargs = client.delete.call_args
    flt = kwargs["points_selector"].filter
    assert flt.must[0].key == "doc_id"
    assert flt.must[0].match.value == str(doc_id)


def test_upsert_image_points_writes_image_payload() -> None:
    from pathlib import Path

    from qdrant_client.models import SparseVector

    from app.core.identity import document_id, image_point_id
    from app.ingest.caption import CaptionedImage
    from app.ingest.store import upsert_image_points

    class FakeClient:
        def __init__(self) -> None:
            self.points = []

        def upsert(self, collection_name, points) -> None:
            self.points.extend(points)

    client = FakeClient()
    doc_id = document_id("book.pdf")
    images = [
        CaptionedImage(ref=f"{doc_id}_p4_i0.png", path=Path("x.png"), caption="Figure 5-2: RLHF loop.")
    ]

    count = upsert_image_points(
        client,
        "hybrid_docs",
        doc_id,
        images,
        dense_vectors=[[0.5] * 3072],
        sparse_vectors=[SparseVector(indices=[1], values=[0.7])],
        filename="book.pdf",
        language="en",
    )

    assert count == 1
    payload = client.points[0].payload
    assert str(client.points[0].id) == str(image_point_id(doc_id, images[0].ref))
    assert payload["content_type"] == "image"
    assert payload["image_ref"] == images[0].ref
    assert payload["caption"] == "Figure 5-2: RLHF loop."
    assert payload["text"] == payload["caption"]  # search + grounding read `text`
    assert payload["page"] == 5  # 0-based _p4 -> page 5
    assert payload["filename"] == "book.pdf"
    assert payload["language"] == "en"


def test_upsert_image_points_rejects_misaligned_vectors() -> None:
    from pathlib import Path

    from app.core.identity import document_id
    from app.ingest.caption import CaptionedImage
    from app.ingest.store import upsert_image_points

    class FakeClient:
        def upsert(self, collection_name, points) -> None:
            raise AssertionError("must not upsert on misaligned input")

    with pytest.raises(ValueError):
        upsert_image_points(
            FakeClient(), "hybrid_docs", document_id("a.pdf"),
            [CaptionedImage("a_p1_i0.png", Path("x.png"), "cap")],
            dense_vectors=[],
            sparse_vectors=[],
            filename="a.pdf",
            language="en",
        )
