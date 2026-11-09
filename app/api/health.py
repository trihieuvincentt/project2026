"""Health endpoint: GET /api/health."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request

from app.core.health import QdrantHealthDependency

router = APIRouter(prefix="/api")


@router.get("/health")
def health(qdrant: QdrantHealthDependency = Depends()) -> dict:
    try:
        points_count, documents_count = qdrant.counts()
    except Exception as exc:  # pragma: no cover - defensive
        raise HTTPException(status_code=503, detail=f"Qdrant unavailable: {exc}") from exc
    return {
        "status": "ok",
        "points_count": points_count,
        "documents_count": documents_count,
    }
