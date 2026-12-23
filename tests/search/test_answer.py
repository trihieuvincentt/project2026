"""Tests for answer generation with Gemini using retrieved context."""
from __future__ import annotations

import logging

from google.genai.errors import APIError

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
        self._calls.append(
            {
                "model": model,
                "prompt": prompt,
                "parts": [part for content in contents for part in content.parts],
                "config": config,
            }
        )
        if self._fail:
            raise TimeoutError("gemini answer generation timed out")
        return _FakeResponse(self._reply)


class FakeGemini:
    """Stub Gemini client: client.models.generate_content."""

    def __init__(self, reply: str = "Câu trả lời mẫu", fail: bool = False) -> None:
        self.calls: list = []
        self.models = _FakeModels(reply, self.calls, fail)

    @property
    def last_parts(self) -> list:
        return self.calls[-1]["parts"]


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


def test_generate_answer_puts_math_policy_in_system_instruction() -> None:
    fake = FakeGemini(reply="Công thức: $A_n^k = \\frac{n!}{(n-k)!}$")
    results = [
        _SearchResult(
            payload={"filename": "Sotaytoanhoc.pdf", "text": "Chỉnh hợp chập k"},
            rrf_score=0.9,
            snippet="Chỉnh hợp chập k",
        )
    ]

    generate_answer("Công thức chỉnh hợp là gì?", results, client=fake)

    system_instruction = fake.calls[0]["config"].system_instruction
    assert "LaTeX" in system_instruction
    assert "Không in ra placeholder" in system_instruction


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


def test_generate_answer_logs_provider_failure_and_returns_fallback(caplog) -> None:
    fake = FakeGemini(fail=True)

    results = [
        _SearchResult(
            payload={"filename": "doc.pdf", "text": "some content"},
            rrf_score=0.5,
            snippet="some content",
        ),
    ]

    with caplog.at_level(logging.ERROR, logger="app.search.answer"):
        answer = generate_answer("câu hỏi", results, client=fake)

    assert "sự cố" in answer.answer or "lỗi" in answer.answer.lower()
    assert answer.sources == []
    assert "Gemini answer generation failed" in caplog.text
    assert "gemini answer generation timed out" in caplog.text
    assert len(fake.calls) == 2


def test_generate_answer_retries_gemini_503_then_succeeds() -> None:
    class _FakeAPIError(APIError):
        def __init__(self, code: int) -> None:
            Exception.__init__(self, f"{code} UNAVAILABLE")
            self.code = code

    fake = FakeGemini(reply="Recovered answer")
    original_call = fake.models.generate_content
    attempts = 0

    def fail_once_then_succeed(**kwargs):
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            raise _FakeAPIError(503)
        return original_call(**kwargs)

    fake.models.generate_content = fail_once_then_succeed
    results = [
        _SearchResult(
            payload={"filename": "doc.pdf", "text": "some content"},
            rrf_score=0.5,
            snippet="some content",
        ),
    ]

    answer = generate_answer("câu hỏi", results, client=fake)

    assert answer.answer == "Recovered answer"
    assert attempts == 2


def _image_result(image_ref: str, caption: str) -> _SearchResult:
    return _SearchResult(
        payload={"filename": "book.pdf", "content_type": "image", "image_ref": image_ref, "text": caption},
        rrf_score=0.8,
        snippet=caption,
    )


def test_generate_answer_attaches_image_bytes_for_image_results(tmp_path) -> None:
    from PIL import Image

    ref = "doc_p4_i0.png"
    Image.new("RGB", (64, 64), (0, 128, 255)).save(tmp_path / ref)

    fake = FakeGemini()
    generate_answer("Hình này mô tả gì?", [_image_result(ref, "A blue square.")], client=fake, images_dir=tmp_path)

    parts = fake.last_parts
    assert any(getattr(p, "inline_data", None) is not None for p in parts), "image bytes must be attached"
    assert any(getattr(p, "text", None) and "A blue square." in p.text for p in parts)


def test_missing_image_file_is_skipped_not_fatal(tmp_path) -> None:
    fake = FakeGemini()
    answer = generate_answer(
        "Hình này mô tả gì?",
        [_image_result("absent_p1_i0.png", "Caption only.")],
        client=fake,
        images_dir=tmp_path,
    )

    assert "Caption only." in fake.calls[0]["prompt"]
    assert answer.answer == "Câu trả lời mẫu"


def test_at_most_three_images_are_attached(tmp_path) -> None:
    from PIL import Image

    refs = [f"doc_p{i}_i0.png" for i in range(5)]
    for i, ref in enumerate(refs):
        Image.new("RGB", (64, 64), (i, 0, 0)).save(tmp_path / ref)

    fake = FakeGemini()
    generate_answer("q", [_image_result(r, f"Caption {r}") for r in refs], client=fake, images_dir=tmp_path)

    attached = [p for p in fake.last_parts if getattr(p, "inline_data", None) is not None]
    assert len(attached) == 3


def test_image_ref_cannot_escape_images_dir(tmp_path) -> None:
    """A hostile image_ref must not read outside images_dir."""
    outside = tmp_path.parent / "secret.png"
    outside.write_bytes(b"\x89PNG\r\n\x1a\nnot-really")

    fake = FakeGemini()
    generate_answer("q", [_image_result("../secret.png", "Cap.")], client=fake, images_dir=tmp_path)

    assert all(getattr(p, "inline_data", None) is None for p in fake.last_parts)
