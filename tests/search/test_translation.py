"""Tests for Vietnamese->English query translation with a stub Gemini client."""
from __future__ import annotations

from app.search.translation import translate_query_to_english


class _FakeModels:
    def __init__(self, reply: str, calls: list, fail: bool) -> None:
        self._reply = reply
        self._calls = calls
        self._fail = fail

    def generate_content(self, *, model, contents, config):
        self._calls.append(contents if isinstance(contents, str) else str(contents))
        if self._fail:
            raise RuntimeError("gemini translation down")
        return type("R", (), {"text": self._reply})()


class FakeTranslator:
    """Stub Gemini client: client.models.generate_content."""

    def __init__(self, reply: str = "hybrid search", fail: bool = False) -> None:
        self.calls: list = []
        self.models = _FakeModels(reply, self.calls, fail)


def test_vietnamese_query_is_translated() -> None:
    fake = FakeTranslator(reply="hybrid search")
    out = translate_query_to_english("tìm kiếm lai", "vi", client=fake)
    assert out == "hybrid search"


def test_english_query_skips_translation() -> None:
    fake = FakeTranslator()
    out = translate_query_to_english("hybrid search", "en", client=fake)
    assert out is None
    assert fake.calls == []


def test_unknown_language_skips_translation() -> None:
    fake = FakeTranslator()
    out = translate_query_to_english("!!!", "unknown", client=fake)
    assert out is None
    assert fake.calls == []


def test_translation_failure_returns_none() -> None:
    fake = FakeTranslator(fail=True)
    out = translate_query_to_english("tìm kiếm lai", "vi", client=fake)
    assert out is None


def test_empty_translation_rejected() -> None:
    fake = FakeTranslator(reply="   ")
    out = translate_query_to_english("tìm kiếm lai", "vi", client=fake)
    assert out is None
