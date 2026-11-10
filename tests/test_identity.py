"""Tests for deterministic document/chunk identity (UUID5)."""
from __future__ import annotations

import uuid

from app.core.identity import chunk_id, document_id


def test_document_id_is_deterministic() -> None:
    a = document_id("syllabus.pdf")
    b = document_id("syllabus.pdf")
    assert a == b
    assert isinstance(a, uuid.UUID)


def test_document_id_normalizes_filename() -> None:
    """Case and surrounding whitespace must not change identity."""
    assert document_id("Syllabus.PDF") == document_id(" syllabus.pdf ")


def test_different_filenames_differ() -> None:
    assert document_id("a.pdf") != document_id("b.pdf")


def test_chunk_id_is_deterministic_and_ordered() -> None:
    doc = document_id("syllabus.pdf")
    assert chunk_id(doc, 0) == chunk_id(doc, 0)
    assert chunk_id(doc, 0) != chunk_id(doc, 1)
    # Different documents never collide on the same index
    other = document_id("other.pdf")
    assert chunk_id(doc, 0) != chunk_id(other, 0)


def test_image_point_id_is_deterministic_and_doc_scoped() -> None:
    from app.core.identity import image_point_id

    doc_a = document_id("a.pdf")
    doc_b = document_id("b.pdf")
    first = image_point_id(doc_a, "a_p1_i0.png")
    assert first == image_point_id(doc_a, "a_p1_i0.png")  # stable across calls
    assert first != image_point_id(doc_b, "a_p1_i0.png")  # scoped by doc
    assert first != image_point_id(doc_a, "a_p1_i1.png")  # scoped by image


def test_image_page_from_ref_reads_pdf_naming_convention() -> None:
    from app.core.identity import image_page_from_ref

    assert image_page_from_ref("doc-uuid_p10_i0.png") == 11  # 0-based index -> 1-based page
    assert image_page_from_ref("doc-uuid_p0_i2.png") == 1
    assert image_page_from_ref("doc-uuid_media3.png") is None  # DOCX naming
    assert image_page_from_ref("") is None
