"""Tests for the answer measurement script (no network)."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from app.evaluation.retrieval_eval import GoldenCase
from app.search.answer import AnswerResult
from scripts.measure_answers import _select_context, format_report, run_measurement

_VERDICT_OK = json.dumps({"faithful": True, "citations_ok": True, "relevant": True, "problem": ""})
_TEXT_PAYLOAD = {"filename": "a.pdf", "chunk_index": 0, "text": "Nội dung tài liệu", "content_type": "markdown"}


class _Result:
    def __init__(self, payload: dict, snippet: str = "") -> None:
        self.payload = payload
        self.rrf_score = 0.5
        self.snippet = snippet


def _case(cid: str) -> GoldenCase:
    return GoldenCase(
        id=cid, question=f"q{cid}", language="en", kind="text",
        expected=[{"filename": "a.pdf", "chunk_index": 0}], acceptable=[], notes="",
    )


def _fake_search(payloads: list[dict]):
    def search(query: str, top_k: int = 10, **kwargs):
        return [_Result(p, p.get("text", "")[:50]) for p in payloads[:top_k]]
    return search


def _fake_answer(text: str):
    def answer_fn(query: str, results: list) -> AnswerResult:
        return AnswerResult(answer=text, sources=[], model="stub")
    return answer_fn


def test_run_measurement_scores_a_fully_correct_case() -> None:
    seen = {}

    def judge(question, answer, source_texts, image_results):
        seen.update(question=question, answer=answer, source_texts=source_texts)
        return _VERDICT_OK

    rows, summary = run_measurement(
        [_case("c1")], _fake_search([_TEXT_PAYLOAD]),
        _fake_answer("Trả lời là A [Nguồn 1]."), judge,
    )

    row = rows[0]
    assert row["faithful"] and row["citations_ok"] and row["relevant"] and row["answer_ok"]
    assert "error" not in row and "judge_error" not in row
    assert seen["source_texts"] == ["Nội dung tài liệu"]
    assert summary["answer_ok_rate"] == 1.0 and summary["judged"] == 1


def test_judge_sees_the_full_chunk_text_the_answer_model_saw() -> None:
    full_text = "padding " * 40 + "BẢNG QUAN TRỌNG 5-1"
    seen = {}

    def judge(question, answer, source_texts, image_results):
        seen["source_texts"] = source_texts
        return _VERDICT_OK

    run_measurement([_case("c1")], _fake_search([_TEXT_PAYLOAD | {"text": full_text}]),
                    _fake_answer("A [Nguồn 1]."), judge)

    assert seen["source_texts"] == [full_text]  # full text, never the truncated snippet


def test_judge_receives_the_same_image_results_capped_at_three() -> None:
    payloads = [
        {"filename": "a.pdf", "content_type": "image", "image_ref": f"p{i}_i0.png", "text": f"cap {i}"}
        for i in range(5)
    ]
    seen = {}

    def judge(question, answer, source_texts, image_results):
        seen["images"] = list(image_results)
        return _VERDICT_OK

    run_measurement([_case("c1")], _fake_search(payloads), _fake_answer("A [Nguồn 1]."), judge)

    assert len(seen["images"]) == 3
    assert all(r.payload["content_type"] == "image" for r in seen["images"])


def test_select_context_returns_top_five_full_texts() -> None:
    payloads = [
        {"filename": "a.pdf", "chunk_index": i, "text": f"t{i}", "content_type": "markdown"}
        for i in range(8)
    ]
    source_texts, image_results = _select_context([_Result(p, p["text"][:20]) for p in payloads])
    assert source_texts == [f"t{i}" for i in range(5)]
    assert image_results == []


def test_answer_failure_counts_as_failed_case_without_judging() -> None:
    judge_calls = []

    def judge(*args):
        judge_calls.append(args)
        return _VERDICT_OK

    apology = "Xin lỗi, hệ thống đang gặp sự cố khi tạo câu trả lời. Vui lòng thử lại sau."
    rows, summary = run_measurement(
        [_case("c1")], _fake_search([_TEXT_PAYLOAD]), _fake_answer(apology), judge,
    )

    assert rows[0]["faithful"] is False and rows[0]["answer_ok"] is False
    assert rows[0]["error"]  # explicit error row
    assert judge_calls == []  # the apology is never judged as a real answer
    assert summary["answer_ok_rate"] == 0.0 and summary["judged"] == 1


def test_search_failure_is_an_error_row_and_does_not_stop_the_run() -> None:
    def flaky_search(query: str, top_k: int = 10, **kwargs):
        if query == "qc2":
            raise RuntimeError("qdrant down")
        return [_Result(_TEXT_PAYLOAD, "Nội dung tài liệu")]

    rows, summary = run_measurement(
        [_case("c1"), _case("c2")], flaky_search,
        _fake_answer("A [Nguồn 1]."), lambda *a: _VERDICT_OK,
    )

    assert rows[1]["error"] and rows[1]["answer_ok"] is False
    assert rows[0]["answer_ok"] is True
    assert summary["cases"] == 2


def test_judge_error_is_excluded_from_rates_and_listed() -> None:
    def bad_judge(*args):
        raise RuntimeError("judge down")

    rows, summary = run_measurement(
        [_case("c1")], _fake_search([_TEXT_PAYLOAD]), _fake_answer("A [Nguồn 1]."), bad_judge,
    )

    assert rows[0]["judge_error"].startswith("RuntimeError")
    assert summary["judged"] == 0 and summary["answer_ok_rate"] == 0.0
    assert summary["errors"] == ["c1: RuntimeError: judge down"]


def test_judge_malformed_json_becomes_a_judge_error() -> None:
    rows, _ = run_measurement(
        [_case("c1")], _fake_search([_TEXT_PAYLOAD]),
        _fake_answer("A [Nguồn 1]."), lambda *a: "không phải JSON",
    )

    assert "ValueError" in rows[0]["judge_error"]


def test_citation_flags_are_display_only() -> None:
    payloads = [_TEXT_PAYLOAD, _TEXT_PAYLOAD | {"chunk_index": 1, "text": "Nội dung khác"}]
    rows, _ = run_measurement(
        [_case("c1")], _fake_search(payloads),
        _fake_answer("X [Nguồn 9]."), lambda *a: _VERDICT_OK,
    )

    assert any("OUT-OF-RANGE" in f and "[Nguồn 9]" in f for f in rows[0]["flags"])
    assert rows[0]["citations_ok"] is True  # judge verdict untouched by the flag


def test_no_citation_flag_when_answer_cites_nothing() -> None:
    rows, _ = run_measurement(
        [_case("c1")], _fake_search([_TEXT_PAYLOAD]),
        _fake_answer("Trả lời không có trích dẫn."), lambda *a: _VERDICT_OK,
    )

    assert "NO-CITATION" in rows[0]["flags"]


def test_run_measurement_paces_requests_with_delay(monkeypatch) -> None:
    sleeps: list[float] = []
    monkeypatch.setattr("scripts.measure_answers.sleep", sleeps.append)

    run_measurement(
        [_case("c1"), _case("c2"), _case("c3")], _fake_search([_TEXT_PAYLOAD]),
        _fake_answer("A [Nguồn 1]."), lambda *a: _VERDICT_OK, delay_seconds=5.0,
    )

    assert sleeps == [5.0, 5.0]  # between cases only, not after the last


def test_run_measurement_skips_delay_when_unset(monkeypatch) -> None:
    sleeps: list[float] = []
    monkeypatch.setattr("scripts.measure_answers.sleep", sleeps.append)

    run_measurement(
        [_case("c1"), _case("c2")], _fake_search([_TEXT_PAYLOAD]),
        _fake_answer("A [Nguồn 1]."), lambda *a: _VERDICT_OK,
    )

    assert sleeps == []


def test_direct_script_execution_resolves_the_search_wiring(tmp_path) -> None:
    """`python scripts/measure_answers.py` (the README/spec form) runs with the
    scripts dir as sys.path[0] and the repo root absent — the cross-script
    wiring import must resolve there too, not only under `python -m`/pytest."""
    repo = Path(__file__).resolve().parents[2]
    scripts_dir = str(repo / "scripts")
    code = "\n".join(
        [
            "import sys",
            f"sys.path.insert(0, r'{scripts_dir}')",
            "import measure_answers",
            "measure_answers._production_search_fn  # resolved at import time",
            "print('ok')",
        ]
    )
    result = subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
        cwd=tmp_path,
        timeout=120,
    )
    assert result.returncode == 0, result.stderr
    assert "ok" in result.stdout


def test_format_report_renders_aggregate_and_per_case_table() -> None:
    from app.evaluation.answer_eval import aggregate

    rows = [
        {"id": "c1", "question": "Câu hỏi 1", "answer": "Trả lời 1", "faithful": True,
         "citations_ok": True, "relevant": True, "answer_ok": True, "problem": ""},
        {"id": "c2", "question": "Câu hỏi 2", "answer": "Trả lời 2",
         "judge_error": "ValueError: x", "problem": "judge_error"},
    ]
    report = format_report(rows, aggregate(rows), "2026-11-17")

    assert "# Answer baseline" in report
    assert "- Cases: 2" in report
    assert "- Judged: 1 (judge errors excluded from rates)" in report
    assert "answer_ok_rate: 1.000" in report
    assert "ERRORS (1): c2: ValueError: x" in report
    assert "| c1 |" in report and "| c2 |" in report
