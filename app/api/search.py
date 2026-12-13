"""POST /api/search endpoint."""
from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.search.hybrid import SearchResult, search as hybrid_search

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api")

# Injected by create_app(); tests replace them.
_search_fn = None
_answer_fn = None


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
    answer: str | None = None
    answer_sources: list[dict] | None = None
    answer_model: str | None = None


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

    answer = answer_sources = answer_model = None
    if _answer_fn is not None:
        try:
            generated = _answer_fn(body.query, results)
            answer = generated.answer
            answer_sources = generated.sources
            answer_model = generated.model
        except Exception as exc:  # noqa: BLE001
            # Generation is best-effort: search results must still be returned.
            logger.exception("Answer generation failed")
            answer = "Xin lỗi, hệ thống đang gặp sự cố khi tạo câu trả lời. Vui lòng thử lại sau."
            answer_sources = []
            answer_model = None

    return SearchResponse(
        results=[_to_out(r) for r in results],
        answer=answer,
        answer_sources=answer_sources,
        answer_model=answer_model,
    )
