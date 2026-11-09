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
