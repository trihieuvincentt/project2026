"""Answer generation: synthesize an answer from retrieved search snippets using Gemini.

This is the RAG generation step: after hybrid search returns candidate chunks,
an LLM (Gemini) reads the snippets and produces a grounded answer with source
citations. Retrieved images (payload content_type == "image") are attached as
real image bytes so the model can answer about details visible only inside the
figure. Transient provider failures (timeouts, 429/5xx) are retried once; any
final failure degrades gracefully with an error message instead of crashing
the search response.
"""
from __future__ import annotations

import logging
from pathlib import Path

from google import genai
from google.genai.errors import APIError
from google.genai import types

from app.core.config import get_settings
from app.core.retry import TransientError, with_retries

logger = logging.getLogger(__name__)

# gemini-2.0-flash was retired by Google (404 "no longer available");
# the API now points to the 3.8 generation for generateContent.
ANSWER_MODEL = "gemini-3.8-flash"
MAX_CONTEXT_SNIPPETS = 5
MAX_CONTEXT_IMAGES = 3
DEFAULT_IMAGES_DIR = Path("data/images")


class AnswerResult:
    """Result of answer generation: the answer text, source citations, model used."""

    def __init__(self, answer: str, sources: list[dict], model: str):
        self.answer = answer
        self.sources = sources
        self.model = model


def _image_parts(image_results: list, base: Path) -> list:
    """Read image bytes for retrieved image points, guarded to images_dir."""
    parts: list = []
    resolved_base = base.resolve()
    for r in image_results:
        image_ref = str((r.payload or {}).get("image_ref", ""))
        if not image_ref or "\\" in image_ref or "/" in image_ref:
            continue  # hostile or malformed ref
        candidate = (base / image_ref).resolve()
        if resolved_base not in candidate.parents:
            continue  # must stay inside images_dir
        try:
            data = candidate.read_bytes()
        except OSError:
            continue
        mime = "image/jpeg" if candidate.suffix.lower() in {".jpg", ".jpeg"} else "image/png"
        parts.append(types.Part.from_bytes(data=data, mime_type=mime))
    return parts


def generate_answer(
    query: str,
    results: list,
    client=None,
    images_dir: Path | None = None,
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
        "Không bịa đặt. Với công thức toán, trả lời bằng LaTeX hợp lệ "
        "bên trong $...$ cho công thức nội dòng hoặc $$...$$ cho công thức riêng dòng. "
        "Không in ra placeholder như <!-- formula-not-decoded -->. "
        "Trả lời bằng ngôn ngữ của câu hỏi."
    )

    def call() -> str:
        image_results = [
            r for r in results[:MAX_CONTEXT_SNIPPETS]
            if (r.payload or {}).get("content_type") == "image"
        ][:MAX_CONTEXT_IMAGES]
        parts = [
            types.Part.from_text(
                text=f"Câu hỏi: {query}\n\nTài liệu tham khảo:\n{context}"
            )
        ]
        if image_results:
            parts.extend(_image_parts(image_results, images_dir or DEFAULT_IMAGES_DIR))
        try:
            response = client.models.generate_content(
                model=ANSWER_MODEL,
                contents=[types.Content(role="user", parts=parts)],
                config=types.GenerateContentConfig(
                    temperature=0.3,
                    system_instruction=system_instruction,
                ),
            )
        except TimeoutError as exc:
            raise TransientError(f"answer generation timeout: {exc}") from exc
        except ConnectionError as exc:
            raise TransientError(f"answer generation connection error: {exc}") from exc
        except APIError as exc:
            if exc.code == 429 or 500 <= exc.code < 600:
                raise TransientError(
                    f"Gemini API returned transient status {exc.code}"
                ) from exc
            raise

        text = (response.text or "").strip()
        if not text:
            raise ValueError("empty answer from provider")
        return text

    try:
        answer = with_retries(call, attempts=2, base_delay=0.5)
    except Exception:  # noqa: BLE001
        logger.exception("Gemini answer generation failed")
        answer = "Xin lỗi, hệ thống đang gặp sự cố khi tạo câu trả lời. Vui lòng thử lại sau."
        sources = []  # failed generation must not present stale citations

    return AnswerResult(answer=answer, sources=sources, model=ANSWER_MODEL)
