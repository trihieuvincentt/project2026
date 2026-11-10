"""Answer generation: synthesize an answer from retrieved search snippets using Gemini.

This is the RAG generation step: after hybrid search returns candidate chunks,
an LLM (Gemini) reads the snippets and produces a grounded answer with source
citations. Transient provider failures (timeouts, 429/5xx) are retried once;
any final failure degrades gracefully with an error message instead of
crashing the search response.
"""
from __future__ import annotations

from google import genai
from google.genai import types

from app.core.config import get_settings
from app.core.retry import TransientError, with_retries

# gemini-2.0-flash was retired by Google (404 "no longer available");
# the API now points to the 3.8 generation for generateContent.
ANSWER_MODEL = "gemini-3.8-flash"
MAX_CONTEXT_SNIPPETS = 5


class AnswerResult:
    """Result of answer generation: the answer text, source citations, model used."""

    def __init__(self, answer: str, sources: list[dict], model: str):
        self.answer = answer
        self.sources = sources
        self.model = model


def generate_answer(
    query: str,
    results: list,
    client=None,
) -> AnswerResult:
    """Generate a grounded answer from retrieved search results.

    Args:
        query: the user's original search question.
        results: list of SearchResult from hybrid search (payload + snippet +
            scores). Only snippets/text are used as context.
        client: injectable Gemini client (defaults to real client from settings).

    Returns:
        AnswerResult with answer text, source citations, and model name.
        If no results are provided, returns a "not found" answer without
        calling the provider. If the provider fails, returns an error message.
    """
    if not results:
        return AnswerResult(
            answer="Không tìm thấy tài liệu liên quan để trả lời câu hỏi.",
            sources=[],
            model=ANSWER_MODEL,
        )

    # Build context from top snippets, with source citations.
    context_parts: list[str] = []
    sources: list[dict] = []
    for i, r in enumerate(results[:MAX_CONTEXT_SNIPPETS]):
        payload = r.payload or {}
        # Use the FULL chunk text as context (not r.snippet, which is
        # truncated to 200 chars for display) so an LLM can ground its
        # answer on the actual document content — e.g. a table that sits
        # past the snippet boundary.
        text = payload.get("text") or r.snippet
        context_parts.append(f"[Nguồn {i + 1}] {text}")
        sources.append(
            {
                "index": i + 1,
                "filename": payload.get("filename", "unknown"),
                "text": text[:200],
                "score": r.rrf_score,
            }
        )

    context = "\n\n".join(context_parts)

    if client is None:
        settings = get_settings()
        client = genai.Client(api_key=settings.gemini_api_key)

    system_instruction = (
        "Bạn là trợ lý trả lời câu hỏi dựa trên tài liệu được cung cấp. "
        "Chỉ sử dụng thông tin từ tài liệu tham khảo. Trích dẫn nguồn theo "
        "dạng [Nguồn X]. Nếu tài liệu không đủ thông tin, hãy nói rõ. "
        "Không bịa đặt. Trả lời bằng ngôn ngữ của câu hỏi."
    )

    def call() -> str:
        try:
            response = client.models.generate_content(
                model=ANSWER_MODEL,
                contents=[
                    types.Content(
                        role="user",
                        parts=[
                            types.Part.from_text(
                                text=f"Câu hỏi: {query}\n\nTài liệu tham khảo:\n{context}\n\n{system_instruction}"
                            )
                        ],
                    )
                ],
                config=types.GenerateContentConfig(temperature=0.3),
            )
        except TimeoutError as exc:
            raise TransientError(f"answer generation timeout: {exc}") from exc
        except ConnectionError as exc:
            raise TransientError(f"answer generation connection error: {exc}") from exc

        text = (response.text or "").strip()
        if not text:
            raise ValueError("empty answer from provider")
        return text

    try:
        answer = with_retries(call, attempts=2, base_delay=0.5)
    except Exception:  # noqa: BLE001
        answer = "Xin lỗi, hệ thống đang gặp sự cố khi tạo câu trả lời. Vui lòng thử lại sau."
        sources = []  # failed generation must not present stale citations

    return AnswerResult(answer=answer, sources=sources, model=ANSWER_MODEL)
