"""Deterministic UUID5-based document and chunk identity."""
from __future__ import annotations

import uuid


def document_id(filename: str) -> uuid.UUID:
    """Stable UUID5 from a normalized filename (lowercased, stripped)."""
    normalized = filename.strip().lower()
    return uuid.uuid5(uuid.NAMESPACE_URL, f"doc:{normalized}")


def chunk_id(doc_id: uuid.UUID, chunk_index: int) -> uuid.UUID:
    """Stable UUID5 from (doc_id, chunk_index)."""
    return uuid.uuid5(uuid.NAMESPACE_URL, f"chunk:{doc_id}:{chunk_index}")
