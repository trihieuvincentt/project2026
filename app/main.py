"""FastAPI application factory."""
from __future__ import annotations

from fastapi import FastAPI

from app.api.health import router as health_router
from app.core.health import QdrantHealthDependency


def create_app(qdrant_health: QdrantHealthDependency | None = None) -> FastAPI:
    """Build the FastAPI app.

    qdrant_health lets tests replace the collection-statistics dependency
    with a stub; production wiring (Qdrant counts) lands in Task 5.
    """
    app = FastAPI(title="Hybrid Search RAG", version="0.1.0")
    if qdrant_health is not None:
        app.dependency_overrides[QdrantHealthDependency] = lambda: qdrant_health
    app.include_router(health_router)
    return app


app = create_app()
