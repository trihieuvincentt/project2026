"""Tests for golden-question proposal (provider call is faked)."""
from __future__ import annotations

import json
from pathlib import Path

from app.evaluation.retrieval_eval import load_golden_set
from scripts.propose_golden_questions import (
    build_prompt,
    propose_questions,
    sample_sources,
    to_golden_cases,
)


class FakeModels:
    def __init__(self, replies: list[str], calls: list) -> None:
        self._replies = replies
        self._calls = calls

    def generate_content(self, *, model, contents, config):
        self._calls.append(contents)
        return type("R", (), {"text": self._replies.pop(0)})()


class FakeClient:
    def __init__(self, replies: list[str]) -> None:
        self.calls: list = []
        self.models = FakeModels(replies, self.calls)


def test_build_prompt_mentions_the_content_and_forbids_naming_the_source() -> None:
    prompt = build_prompt({"text": "Khúc Hạo là người mở đầu cải cách.", "language": "vi"})

    assert "Khúc Hạo" in prompt
    assert "do not mention" in prompt.lower()


def test_propose_questions_labels_each_question_with_its_source() -> None:
    client = FakeClient(["Ai là người mở đầu cải cách?"])
    sources = [
        {
            "filename": "lsvn.docx",
            "chunk_index": 14,
            "text": "Khúc Hạo được coi là nhà cải cách mở đầu.",
            "language": "vi",
            "content_type": "markdown",
        }
    ]

    out = propose_questions(sources, client=client)

    assert len(out) == 1
    assert out[0]["question"] == "Ai là người mở đầu cải cách?"
    assert out[0]["filename"] == "lsvn.docx"
    assert out[0]["chunk_index"] == 14
    assert out[0]["image_ref"] is None
    assert out[0]["language"] == "vi"


def test_propose_questions_skips_a_failing_source() -> None:
    class Boom:
        class models:
            @staticmethod
            def generate_content(**kwargs):
                raise RuntimeError("provider down")

    sources = [
        {"filename": "a.pdf", "chunk_index": 0, "text": "x", "language": "en"},
        {"filename": "b.pdf", "chunk_index": 1, "text": "y", "language": "en"},
    ]

    out = propose_questions(sources, client=Boom())

    assert out == []


def test_sample_sources_spreads_across_documents() -> None:
    payloads = [
        {"filename": "a.pdf", "chunk_index": i, "text": "t", "language": "en"} for i in range(5)
    ] + [
        {"filename": "b.pdf", "chunk_index": i, "text": "t", "language": "en"} for i in range(5)
    ]

    sampled = sample_sources(payloads, limit=4)

    assert len(sampled) == 4
    assert len({p["filename"] for p in sampled}) == 2


def test_to_golden_cases_assigns_unique_ids_and_loads(tmp_path: Path) -> None:
    out = tmp_path / "candidates.jsonl"
    with open(out, "w", encoding="utf-8") as fh:
        for record in to_golden_cases(
            [
                {"question": "Q1?", "language": "vi", "kind": "text",
                 "filename": "a.pdf", "chunk_index": 3, "image_ref": None},
                {"question": "Q2?", "language": "en", "kind": "image",
                 "filename": "a.pdf", "chunk_index": -1, "image_ref": "doc_p1_i0.png"},
            ]
        ):
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")

    cases = load_golden_set(out)

    assert [c.id for c in cases] == ["c01", "c02"]
    assert cases[1].kind == "image"
