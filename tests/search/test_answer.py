"""Tests for answer generation with Gemini using retrieved context."""
from __future__ import annotations

from app.search.answer import AnswerResult, generate_answer


class _FakeResponse:
    def __init__(self, text: str) -> None:
        self.text = text


class _FakeModels:
    def __init__(self, reply: str, calls: list, fail: bool = False) -> None:
        self._reply = reply
        self._calls = calls
        self._fail = fail

    def generate_content(self, *, model, contents, config):
        prompt = "".join(
            part.text or "" for content in contents for part in content.parts
        )
        self._calls.append({"model": model, "prompt": prompt})
        if self._fail:
            raise TimeoutError("gemini answer generation timed out")
        return _FakeResponse(self._reply)


class FakeGemini:
    """Stub Gemini client: client.models.generate_content."""

    def __init__(self, reply: str = "Câu trả lời mẫu", fail: bool = False) -> None:
        self.calls: list = []
        self.models = _FakeModels(reply, self.calls, fail)


class _SearchResult:
    def __init__(self, payload, rrf_score, snippet) -> None:
        self.payload = payload
        self.rrf_score = rrf_score
        self.snippet = snippet


def test_generate_answer_uses_context_and_cites_sources() -> None:
    fake = FakeGemini(reply="Theo tài liệu, LLM providers bao gồm công ty propriétaire và mã nguồn mở. [Nguồn 1]")

    results = [
        _SearchResult(
            payload={"filename": "llm_book.pdf", "text": "LLM providers can be broadly categorized..."},
            rrf_score=0.9,
            snippet="LLM providers can be broadly categorized into proprietary and open source.",
        ),
        _SearchResult(
            payload={"filename": "other.pdf", "text": "Unrelated content"},
            rrf_score=0.3,
            snippet="Unrelated content",
        ),
    ]

    answer = generate_answer("LLM providers là gì?", results, client=fake)

    assert isinstance(answer, AnswerResult)
    assert "LLM providers" in answer.answer
    assert len(answer.sources) == 2
    assert answer.sources[0]["filename"] == "llm_book.pdf"
    assert answer.model == "gemini-3.8-flash"
    assert len(fake.calls) == 1


def test_generate_answer_empty_results() -> None:
    fake = FakeGemini()

    answer = generate_answer("câu hỏi bất kỳ", [], client=fake)

    assert answer.answer == "Không tìm thấy tài liệu liên quan để trả lời câu hỏi."
    assert answer.sources == []
    assert fake.calls == []  # no Gemini call when no context


def test_generate_answer_uses_full_chunk_text_not_truncated_snippet() -> None:
    """Context sent to Gemini must be the full chunk text; the snippet is
    truncated to 200 chars for display and must not be the LLM context."""
    fake = FakeGemini()

    # Marker sits only past the 200-char snippet boundary, so a truncated
    # snippet provably cannot carry it into the prompt.
    full_text = "padding " * 40 + "\n| Table 5-1. LLM Providers | Name | Category |\n"
    results = [
        _SearchResult(
            payload={"filename": "book.pdf", "text": full_text},
            rrf_score=0.9,
            snippet=full_text[:200],
        ),
    ]

    assert "Table 5-1" not in results[0].snippet  # guard: snippet really lacks it

    generate_answer("Có table 5-1 không?", results, client=fake)

    # The prompt must contain the FULL chunk text, not the 200-char snippet.
    prompt_text = fake.calls[0]["prompt"]
    assert "Table 5-1" in prompt_text


def test_generate_answer_handles_provider_failure_gracefully() -> None:
    fake = FakeGemini(fail=True)

    results = [
        _SearchResult(
            payload={"filename": "doc.pdf", "text": "some content"},
            rrf_score=0.5,
            snippet="some content",
        ),
    ]

    answer = generate_answer("câu hỏi", results, client=fake)

    assert "sự cố" in answer.answer or "lỗi" in answer.answer.lower()
    assert answer.sources == []
