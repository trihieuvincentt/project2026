"""POST /api/ingest multipart upload endpoint."""
from __future__ import annotations

import re
import uuid as uuid_mod
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool

router = APIRouter(prefix="/api")

# Injected by create_app(); tests replace them.
_ingest_hook = None  # callable(saved_path, original_name) -> result dict
_upload_dir: Path | None = None
_max_upload_bytes: int = 20 * 1024 * 1024  # 20MB default (configurable)

SUPPORTED_SUFFIXES = {".txt", ".pdf", ".docx"}


def _sanitize_filename(name: str) -> str:
    """Strip path components and dangerous characters; keep a readable stem."""
    name = name.replace("\\", "/").split("/")[-1]
    name = re.sub(r"[^\w.\- ]", "_", name).strip("._ ")
    return name or "upload"


@router.post("/ingest")
async def post_ingest(files: list[UploadFile] = File(...)) -> dict:
    """Accept one or more PDF/DOCX/TXT uploads; per-file results."""
    if _ingest_hook is None or _upload_dir is None:
        raise HTTPException(status_code=503, detail="ingest not wired")

    results: list[dict] = []
    _upload_dir.mkdir(parents=True, exist_ok=True)

    for upload in files:
        original_name = upload.filename or "upload"
        suffix = Path(original_name).suffix.lower()
        if suffix not in SUPPORTED_SUFFIXES:
            results.append(
                {
                    "filename": original_name,
                    "doc_id": None,
                    "chunks_count": 0,
                    "error": f"unsupported file type: {suffix or '(none)'}",
                }
            )
            continue

        # Generated temp name: uuid + safe suffix — no user path components.
        temp_name = f"{uuid_mod.uuid4().hex}{suffix}"
        temp_path = _upload_dir / temp_name
        try:
            size = 0
            with temp_path.open("wb") as fh:
                while chunk := await upload.read(1024 * 1024):
                    size += len(chunk)
                    if size > _max_upload_bytes:
                        raise ValueError("file exceeds maximum allowed size")
                    fh.write(chunk)

            # Captioning a 40-image PDF can take minutes: run the sync hook
            # in a worker thread so the event loop keeps serving other requests.
            result = await run_in_threadpool(_ingest_hook, temp_path, original_name)
            results.append(result)
        except ValueError as exc:
            results.append(
                {
                    "filename": original_name,
                    "doc_id": None,
                    "chunks_count": 0,
                    "error": str(exc),
                }
            )
        except Exception as exc:  # noqa: BLE001
            results.append(
                {
                    "filename": original_name,
                    "doc_id": None,
                    "chunks_count": 0,
                    "error": f"ingest failed: {exc}",
                }
            )
        finally:
            # Clean temp file after ingest (success or failure)
            try:
                temp_path.unlink(missing_ok=True)
            except OSError:
                pass

    return {"results": results}
