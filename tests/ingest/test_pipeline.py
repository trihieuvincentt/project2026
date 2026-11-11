"""Tests for end-to-end ingest orchestration with fake Gemini/Qdrant."""
from __future__ import annotations

from pathlib import Path

import pytest
import uuid as uuid_mod

from app.core.identity import document_id
from app.ingest.chunk import Chunk
from app.ingest.pipeline import IngestResult, ingest_file, ingest_paths


class FakeEmbedder:
    def __call__(self, texts: list[str]) -> list[list[float]]:
        return [[0.1] * 3072 for _ in texts]


class FakeQdrant:
    def __init__(self) -> None:
        self.upserted: list = []
        self.deleted: list = []

    def collection_exists(self, name: str) -> bool:
        return False  # default: collection missing

    def create_collection(self, **kwargs) -> None:
        pass  # pretend to create it

    def create_payload_index(self, collection_name: str, field_name: str, field_schema) -> None:
        pass  # payload index is idempotent; no-op in tests

    def upsert(self, collection_name, points) -> None:
        self.upserted.extend(points)

    def delete(self, collection_name, points_selector) -> None:
        self.deleted.append(points_selector)


def make_chunk(filename: str, index: int) -> Chunk:
    doc_id = document_id(filename)
    return Chunk(
        id=uuid_mod.uuid5(doc_id, str(index)),
        doc_id=doc_id,
        chunk_index=index,
        text=f"chunk {index}",
        page=None,
        section=None,
        content_type="text",
        language="en",
        image_refs=[],
    )


def write_txt(tmp_path: Path, name: str = "doc.txt") -> Path:
    p = tmp_path / name
    p.write_text("hello hybrid search", encoding="utf-8")
    return p


def test_ingest_file_returns_result_with_counts(tmp_path: Path) -> None:
    qdrant = FakeQdrant()
    result = ingest_file(
        write_txt(tmp_path),
        qdrant_client=qdrant,
        embedder=FakeEmbedder(),
        collection="hybrid_docs",
    )

    assert isinstance(result, IngestResult)
    assert result.error is None
    assert result.chunks_count >= 1
    assert result.doc_id == str(document_id("doc.txt"))
    assert len(qdrant.upserted) == result.chunks_count


def test_same_name_reingest_replaces_old_points(tmp_path: Path) -> None:
    qdrant = FakeQdrant()

    ingest_file(
        write_txt(tmp_path),
        qdrant_client=qdrant,
        embedder=FakeEmbedder(),
        collection="hybrid_docs",
    )
    # Simulate old points from a prior ingest of the same filename
    old_doc = document_id("doc.txt")
    old_points = [make_chunk("doc.txt", 90)]
    qdrant.upserted.extend(old_points)

    ingest_file(
        write_txt(tmp_path),
        qdrant_client=qdrant,
        embedder=FakeEmbedder(),
        collection="hybrid_docs",
    )

    assert len(qdrant.deleted) >= 1  # old document removed on same-name re-ingest


def test_failure_before_replacement_keeps_old_document(tmp_path: Path) -> None:
    class ExplodingEmbedder:
        def __call__(self, texts):
            raise RuntimeError("gemini down")

    qdrant = FakeQdrant()
    result = ingest_file(
        write_txt(tmp_path),
        qdrant_client=qdrant,
        embedder=ExplodingEmbedder(),
        collection="hybrid_docs",
    )

    assert result.error is not None
    assert qdrant.deleted == []  # old document NOT deleted


def test_ingest_paths_reports_per_file_results(tmp_path: Path) -> None:
    qdrant = FakeQdrant()
    (tmp_path / "bad.exe").write_bytes(b"MZ")

    results = ingest_paths(
        [write_txt(tmp_path, "a.txt"), tmp_path / "bad.exe"],
        qdrant_client=qdrant,
        embedder=FakeEmbedder(),
        collection="hybrid_docs",
    )

    assert len(results) == 2
    assert results[0].error is None
    assert results[1].error is not None  # unsupported type fails per-file
    assert results[0].chunks_count >= 1


def test_pipeline_extracts_images_with_doc_id_prefix(tmp_path: Path) -> None:
    """Images must land in data/images named {doc_id}_… so DELETE finds them."""
    import pymupdf

    pdf = tmp_path / "with_image.pdf"
    doc = pymupdf.open()
    page = doc.new_page(width=300, height=300)
    pix = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 4, 4))
    pix.set_rect(pix.irect, (255, 0, 0))
    page.insert_image(pymupdf.Rect(50, 50, 100, 100), pixmap=pix)
    page.insert_text((72, 200), "Page with an embedded image")
    doc.save(pdf)
    doc.close()

    images_dir = tmp_path / "images"
    qdrant = FakeQdrant()
    result = ingest_file(
        pdf,
        qdrant_client=qdrant,
        embedder=FakeEmbedder(),
        collection="hybrid_docs",
        images_dir=images_dir,
    )

    assert result.error is None
    extracted = list(images_dir.iterdir())
    assert extracted, "pipeline must call extract_images"
    for img in extracted:
        assert img.name.startswith(result.doc_id), img.name
    # Chunk payload carries the image ref
    payload0 = qdrant.upserted[0].payload
    assert payload0["image_refs"], "first chunk must reference the image"


def build_pdf_with_big_image(path: Path) -> Path:
    """A PDF page whose embedded image survives both size floors.

    The PNG is random noise so it compresses to well over the 5 KB floor
    (a flat-colour PNG would be filtered out by select_captionable).
    """
    import io
    import random

    import pymupdf
    from PIL import Image

    rng = random.Random(7)
    noise = Image.frombytes(
        "RGB", (200, 200), bytes(rng.randrange(256) for _ in range(200 * 200 * 3))
    )
    buf = io.BytesIO()
    noise.save(buf, format="PNG")

    doc = pymupdf.open()
    page = doc.new_page(width=600, height=600)
    page.insert_image(pymupdf.Rect(50, 50, 450, 450), stream=buf.getvalue())
    page.insert_text((72, 520), "A page with a large decorative figure")
    doc.save(path)
    doc.close()
    return path


def test_ingest_captions_images_and_upserts_image_points(tmp_path: Path) -> None:
    pdf = build_pdf_with_big_image(tmp_path / "fig.pdf")
    qdrant = FakeQdrant()
    seen: list = []

    def fake_captioner(path, language):
        seen.append(path)
        return "A large teal square figure."

    result = ingest_file(
        pdf,
        qdrant_client=qdrant,
        embedder=FakeEmbedder(),
        collection="hybrid_docs",
        images_dir=tmp_path / "images",
        captioner=fake_captioner,
    )

    assert result.error is None
    assert result.images_count == 1
    image_points = [p for p in qdrant.upserted if p.payload.get("content_type") == "image"]
    assert len(image_points) == 1
    assert image_points[0].payload["caption"] == "A large teal square figure."
    assert image_points[0].payload["text"] == "A large teal square figure."


def test_captioning_failure_still_ingests_text(tmp_path: Path) -> None:
    pdf = build_pdf_with_big_image(tmp_path / "fig2.pdf")
    qdrant = FakeQdrant()

    def broken_captioner(path, language):
        raise RuntimeError("vision down")

    result = ingest_file(
        pdf,
        qdrant_client=qdrant,
        embedder=FakeEmbedder(),
        collection="hybrid_docs",
        images_dir=tmp_path / "images",
        captioner=broken_captioner,
    )

    assert result.error is None
    assert result.chunks_count >= 1
    assert result.images_count == 0
    assert any(p.payload.get("content_type") != "image" for p in qdrant.upserted)


def test_reingest_produces_identical_image_point_ids(tmp_path: Path) -> None:
    pdf = build_pdf_with_big_image(tmp_path / "fig3.pdf")
    qdrant = FakeQdrant()
    kwargs = dict(
        qdrant_client=qdrant,
        embedder=FakeEmbedder(),
        collection="hybrid_docs",
        images_dir=tmp_path / "images",
        captioner=lambda p, l: "Stable caption.",
    )

    ingest_file(pdf, **kwargs)
    first_ids = {str(p.id) for p in qdrant.upserted if p.payload.get("content_type") == "image"}
    qdrant.upserted.clear()
    ingest_file(pdf, **kwargs)
    second_ids = {str(p.id) for p in qdrant.upserted if p.payload.get("content_type") == "image"}

    assert first_ids and first_ids == second_ids
