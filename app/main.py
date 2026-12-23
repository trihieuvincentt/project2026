"""FastAPI application factory with real provider-backed defaults."""
from __future__ import annotations

import uuid as uuid_mod
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

import app.api.docs as docs_api
import app.api.ingest as ingest_api
import app.api.search as search_api
from app.api.docs import router as docs_router
from app.api.health import router as health_router
from app.api.ingest import router as ingest_router
from app.api.search import router as search_router
from app.core.config import get_settings
from app.core.health import QdrantHealthDependency
from app.core.qdrant import COLLECTION_NAME, ensure_collection, get_collection_stats, get_qdrant_client

_WEB_DIR = Path(__file__).resolve().parent.parent / "web"
_IMAGES_DIR = Path(__file__).resolve().parent.parent / "data" / "images"
_UPLOAD_DIR = Path(__file__).resolve().parent.parent / "data" / "uploads"
_VENDOR_DIR = Path(__file__).resolve().parent.parent / "web" / "vendor"


def _real_search_fn(qdrant):
    from app.search.hybrid import search as hybrid_search
    from app.search.rerank import rerank_hybrid
    from app.search.translation import translate_query_to_english

    def run(query: str, top_k: int = 10):
        return hybrid_search(
            query,
            top_k=top_k,
            qdrant_client=qdrant,
            translate_fn=translate_query_to_english,
            rerank_fn=rerank_hybrid,
        )

    return run


def _real_answer_fn():
    from app.search.answer import generate_answer

    return generate_answer


def _real_ingest_hook(qdrant):
    from app.ingest.pipeline import ingest_file

    def run(saved_path: Path, original_name: str) -> dict:
        result = ingest_file(saved_path, qdrant_client=qdrant, filename=original_name)
        return {
            "filename": result.filename,
            "doc_id": result.doc_id,
            "chunks_count": result.chunks_count,
            "images_count": result.images_count,
            "error": result.error,
        }

    return run


def _real_delete_fn(qdrant):
    from app.ingest.store import delete_document

    def run(doc_id: str) -> None:
        delete_document(qdrant, COLLECTION_NAME, uuid_mod.UUID(doc_id))

    return run


def _real_health_dependency(qdrant) -> QdrantHealthDependency:
    """Health counts from the live collection; zeros if Qdrant is unreachable
    (a fake URL must not crash the local UI, but see README's caveat)."""

    class _LiveHealth(QdrantHealthDependency):
        def counts(self) -> tuple[int, int]:
            try:
                return get_collection_stats(qdrant, COLLECTION_NAME)
            except Exception:  # noqa: BLE001
                return 0, 0

    return _LiveHealth()


def create_app(
    qdrant_health: QdrantHealthDependency | None = None,
    search_fn=None,
    qdrant_delete=None,
    images_dir: Path | None = None,
    ingest_hook=None,
    upload_dir: Path | None = None,
    max_upload_bytes: int | None = None,
    answer_fn=None,
) -> FastAPI:
    """Build the FastAPI app with real provider-backed defaults.

    Every hook parameter is a TEST OVERRIDE: when omitted, the app wires the
    real implementation (Qdrant client from settings, hybrid search with
    reranking, ingest pipeline, delete with image cleanup, Gemini answer
    generation). Pass ``answer_fn=False`` to disable answer generation.
    """
    settings = get_settings()
    qdrant = get_qdrant_client(settings)
    try:
        ensure_collection(qdrant, COLLECTION_NAME)
    except Exception:  # noqa: BLE001
        # Qdrant unreachable at boot: keep serving; ingest/health retry later.
        pass

    app = FastAPI(title="Hybrid Search RAG", version="0.1.0")
    effective_images = images_dir or _IMAGES_DIR

    app.dependency_overrides[QdrantHealthDependency] = lambda: (
        qdrant_health if qdrant_health is not None else _real_health_dependency(qdrant)
    )
    app.include_router(health_router)

    search_api._search_fn = search_fn if search_fn is not None else _real_search_fn(qdrant)
    # answer_fn=False disables generation (search-only mode); None => real Gemini.
    if answer_fn is False:
        search_api._answer_fn = None
    elif answer_fn is not None:
        search_api._answer_fn = answer_fn
    else:
        real_answer = _real_answer_fn()
        search_api._answer_fn = lambda q, r: real_answer(q, r, images_dir=effective_images)
    app.include_router(search_router)

    docs_api._delete_fn = qdrant_delete if qdrant_delete is not None else _real_delete_fn(qdrant)
    docs_api._images_dir = images_dir or _IMAGES_DIR
    app.include_router(docs_router)

    ingest_api._ingest_hook = ingest_hook if ingest_hook is not None else _real_ingest_hook(qdrant)
    ingest_api._upload_dir = upload_dir or _UPLOAD_DIR
    if max_upload_bytes is not None:
        ingest_api._max_upload_bytes = max_upload_bytes
    app.include_router(ingest_router)

    # Static UI + extracted images
    app.mount("/static", StaticFiles(directory=str(_WEB_DIR)), name="static")
    app.mount("/vendor", StaticFiles(directory=str(_VENDOR_DIR)), name="vendor")
    effective_images.mkdir(parents=True, exist_ok=True)
    app.mount("/images", StaticFiles(directory=str(effective_images)), name="images")

    @app.get("/")
    def index():
        from fastapi.responses import FileResponse

        return FileResponse(_WEB_DIR / "index.html")

    return app
