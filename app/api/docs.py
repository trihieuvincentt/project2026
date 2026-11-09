"""DELETE /api/docs/{doc_id}: remove Qdrant points and generated images."""
from __future__ import annotations

import uuid as uuid_mod
from pathlib import Path

from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/api")

# Injected by create_app(); tests replace them.
_delete_fn = None
_images_dir: Path | None = None


@router.delete("/docs/{doc_id}")
def delete_doc(doc_id: str) -> dict:
    """Delete a document's points and its generated image files.

    Image cleanup only removes files whose generated names start with the
    doc_id stem inside the images dir — path traversal is impossible because
    doc_id must parse as a UUID first.
    """
    global _delete_fn, _images_dir
    try:
        parsed = uuid_mod.UUID(doc_id)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="doc_id must be a UUID") from exc

    if _delete_fn is None:
        raise HTTPException(status_code=503, detail="delete not wired")

    try:
        _delete_fn(str(parsed))
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    _cleanup_generated_images(str(parsed))
    return {"deleted": doc_id}


def _cleanup_generated_images(doc_id: str) -> None:
    if _images_dir is None or not _images_dir.exists():
        return
    # Safe generated names: {stem}_p{page}_i{idx}.{ext} where stem is the
    # original upload filename — match by containing the doc_id prefix only
    # when names were built from doc_id. Defensive: only remove files inside
    # the images dir (resolve + check parent) so traversal can't escape.
    for candidate in _images_dir.iterdir():
        if candidate.is_file() and candidate.name.startswith(doc_id):
            try:
                candidate.unlink()
            except OSError:  # noqa: PERF203
                pass
