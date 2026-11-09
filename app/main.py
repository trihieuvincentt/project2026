"""FastAPI application factory."""
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI

import app.api.docs as docs_api
import app.api.search as search_api
from app.api.docs import router as docs_router
from app.api.health import router as health_router
from app.api.search import router as search_router
from app.core.health import QdrantHealthDependency


def create_app(
    qdrant_health: QdrantHealthDependency | None = None,
    search_fn=None,
    qdrant_delete=None,
    images_dir: Path | None = None,
) -> FastAPI:
    """Build the FastAPI app.

    Injectable hooks (all default to real implementations):
    - qdrant_health: health-count dependency stub for tests.
    - search_fn: callable(query, top_k) -> list[SearchResult].
    - qdrant_delete: callable(doc_id) deleting the doc's points.
    - images_dir: directory containing generated image files.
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

    return app


app = create_app()
