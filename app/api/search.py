"""POST /api/search endpoint."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.search.hybrid import SearchResult, search as hybrid_search

router = APIRouter(prefix="/api")

# Injected by create_app(); tests replace it.
_search_fn = None


class SearchRequest(BaseModel):
    query: str = Field(..., min_length=1)
    top_k: int = Field(10, ge=1, le=50)


class ResultOut(BaseModel):
    payload: dict
    rrf_score: float
    rerank_score: float | None
    snippet: str


class SearchResponse(BaseModel):
    results: list[ResultOut]


def _to_out(r: SearchResult) -> ResultOut:
    return ResultOut(
        payload=r.payload,
        rrf_score=r.rrf_score,
        rerank_score=r.rerank_score,
        snippet=r.snippet,
    )


@router.post("/search", response_model=SearchResponse)
def post_search(body: SearchRequest) -> SearchResponse:
    if _search_fn is None:
        raise HTTPException(status_code=503, detail="search not wired")
    try:
        results = _search_fn(body.query, top_k=body.top_k)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return SearchResponse(results=[_to_out(r) for r in results])
