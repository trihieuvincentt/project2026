"""Deterministic UUID5-based document and chunk identity."""
from __future__ import annotations

import re
import uuid


def document_id(filename: str) -> uuid.UUID:
    """Stable UUID5 from a normalized filename (lowercased, stripped)."""
    normalized = filename.strip().lower()
    return uuid.uuid5(uuid.NAMESPACE_URL, f"doc:{normalized}")


def chunk_id(doc_id: uuid.UUID, chunk_index: int) -> uuid.UUID:
    """Stable UUID5 from (doc_id, chunk_index)."""
    return uuid.uuid5(uuid.NAMESPACE_URL, f"chunk:{doc_id}:{chunk_index}")


def image_point_id(doc_id: uuid.UUID, image_ref: str) -> uuid.UUID:
    """Stable UUID5 from (doc_id, image_ref); re-ingest replaces, never duplicates."""
    return uuid.uuid5(uuid.NAMESPACE_URL, f"img:{doc_id}:{image_ref}")


_PAGE_REF_RE = re.compile(r"_p(\d+)_i\d+\.[A-Za-z0-9]+$")


def image_page_from_ref(image_ref: str) -> int | None:
    """1-based page from the `..._p{N}_i{M}.ext` naming (N is a 0-based index).

    DOCX images (`..._media3.png`) have no page in their name -> None.
    """
    match = _PAGE_REF_RE.search(image_ref)
    return int(match.group(1)) + 1 if match else None
