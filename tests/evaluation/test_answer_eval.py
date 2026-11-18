"""Tests for pure answer-evaluation logic (no network)."""
from __future__ import annotations

import pytest

from app.evaluation.answer_eval import (
    aggregate,
    build_judge_prompt,
    parse_citations,
    parse_verdict,
)


def test_parse_citations_finds_in_range_citations() -> None:
    parsed = parse_citations("X là A [Nguồn 1] và Y là B [nguồn 2].", 3)
    assert parsed["any_citation"] is True
    assert parsed["out_of_range"] == []


def test_parse_citations_flags_out_of_range() -> None:
    parsed = parse_citations("Không có gì như thế [Nguồn 7].", 5)
    assert parsed["out_of_range"] == [7]


def test_parse_citations_flags_missing_citation() -> None:
    parsed = parse_citations("Câu trả lời không trích dẫn nguồn nào.", 5)
    assert parsed["any_citation"] is False


def test_build_judge_prompt_numbers_and_contains_all_parts() -> None:
    prompt = build_judge_prompt(
        "Nguồn nào nêu X?", "X là A [Nguồn 1].", ["Văn bản nguồn 1", "Văn bản nguồn 2"]
    )
    assert "Nguồn nào nêu X?" in prompt
    assert "X là A [Nguồn 1]." in prompt
    assert "[Nguồn 1] Văn bản nguồn 1" in prompt
    assert "[Nguồn 2] Văn bản nguồn 2" in prompt


def test_build_judge_prompt_demands_json_and_refusal_is_not_relevant() -> None:
    prompt = build_judge_prompt("q", "a", ["s"])
    assert "JSON" in prompt  # reply must be a JSON object
    assert "từ chối" in prompt  # refusal rule per spec decision 3


def test_parse_verdict_reads_clean_json() -> None:
    verdict = parse_verdict(
        '{"faithful": true, "citations_ok": false, "relevant": true, "problem": "trích dẫn sai"}'
    )
    assert verdict == {
        "faithful": True, "citations_ok": False, "relevant": True, "problem": "trích dẫn sai",
    }


def test_parse_verdict_reads_fenced_json() -> None:
    raw = '```json\n{"faithful": true, "citations_ok": true, "relevant": true, "problem": ""}\n```'
    verdict = parse_verdict(raw)
    assert verdict["faithful"] is True
    assert verdict["problem"] == ""


def test_parse_verdict_defaults_problem_to_empty_string() -> None:
    verdict = parse_verdict('{"faithful": true, "citations_ok": true, "relevant": true}')
    assert verdict["problem"] == ""


def test_parse_verdict_raises_on_prose_without_json() -> None:
    with pytest.raises(ValueError):
        parse_verdict("Không thể chấm câu trả lời này.")


def test_parse_verdict_raises_on_missing_boolean() -> None:
    with pytest.raises(ValueError):
        parse_verdict('{"faithful": true, "problem": "thiếu citations_ok"}')


def _good_row(cid: str) -> dict:
    return {"id": cid, "faithful": True, "citations_ok": True, "relevant": True, "answer_ok": True}


def _bad_row(cid: str) -> dict:
    return {"id": cid, "faithful": False, "citations_ok": False, "relevant": False, "answer_ok": False}


def test_aggregate_rates_over_judged_rows() -> None:
    summary = aggregate([_good_row("c1"), _bad_row("c2")])
    assert summary["cases"] == 2 and summary["judged"] == 2
    assert summary["faithful_rate"] == 0.5
    assert summary["answer_ok_rate"] == 0.5
    assert summary["errors"] == []


def test_aggregate_excludes_judge_errors_from_rates() -> None:
    rows = [_good_row("c1"), {"id": "c2", "judge_error": "ValueError: no JSON", "problem": "judge_error"}]
    summary = aggregate(rows)
    assert summary["cases"] == 2 and summary["judged"] == 1
    assert summary["faithful_rate"] == 1.0
    assert summary["errors"] == ["c2: ValueError: no JSON"]


def test_aggregate_counts_answer_errors_as_failures() -> None:
    rows = [_good_row("c1"), {**_bad_row("c2"), "error": "answer generation failed"}]
    summary = aggregate(rows)
    assert summary["judged"] == 2
    assert summary["answer_ok_rate"] == 0.5
    assert summary["errors"] == ["c2: answer generation failed"]
