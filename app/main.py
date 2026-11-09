"""FastAPI application factory."""
from __future__ import annotations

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
from app.core.health import QdrantHealthDependency

_WEB_DIR = Path(__file__).resolve().parent.parent / "web"
_IMAGES_DIR = Path(__file__).resolve().parent.parent / "data" / "images"


def create_app(
    qdrant_health: QdrantHealthDependency | None = None,
    search_fn=None,
    qdrant_delete=None,
    images_dir: Path | None = None,
    ingest_hook=None,
    upload_dir: Path | None = None,
    max_upload_bytes: int | None = None,
) -> FastAPI:
    """Build the FastAPI app.

    Injectable hooks (all default to real implementations):
    - qdrant_health: health-count dependency stub for tests.
    - search_fn: callable(query, top_k) -> list[SearchResult].
    - qdrant_delete: callable(doc_id) deleting the doc's points.
    - images_dir / upload_dir: data directories (tests use tmp_path).
    - ingest_hook: callable(saved_path, original_name) -> result dict.
    """
    app = FastAPI(title="Hybrid Search RAG", version="0.1.0")

    if qdrant_health is not None:
        app.dependency_overrides[QdrantHealthDependency] = lambda: qdrant_health

    app.include_router(health_router)

    search_api._search_fn = search_fn
    app.include_router(search_router)

    docs_api._delete_fn = qdrant_delete
    docs_api._images_dir = images_dir
    app.include_router(docs_router)

    ingest_api._ingest_hook = ingest_hook
    ingest_api._upload_dir = upload_dir
    if max_upload_bytes is not None:
        ingest_api._max_upload_bytes = max_upload_bytes
    app.include_router(ingest_router)

    # Static UI + extracted images
    app.mount("/static", StaticFiles(directory=str(_WEB_DIR)), name="static")
    effective_images = images_dir or _IMAGES_DIR
    effective_images.mkdir(parents=True, exist_ok=True)
    app.mount("/images", StaticFiles(directory=str(effective_images)), name="images")

    @app.get("/")
    def index() -> FileResponse:  # noqa: F821
        from fastapi.responses import FileResponse

        return FileResponse(_WEB_DIR / "index.html")

    return app


app = create_app()
