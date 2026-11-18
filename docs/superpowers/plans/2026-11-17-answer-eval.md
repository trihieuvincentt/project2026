# Answer Evaluation (LLM-judged) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Measure the production answer layer (search → `generate_answer`) over the 27 approved golden cases with a source-grounded Gemini judge (faithful / citations_ok / relevant, binary per case) and write a dated baseline report.

**Architecture:** Pure logic (citation parsing, judge prompt + verdict parsing, aggregation with the two error denominators) lives in `app/evaluation/answer_eval.py` and is unit-tested without network. One thin script, `scripts/measure_answers.py`, wires the exact production search (imported from `scripts/measure_retrieval.py` so the two baselines cannot drift), the real `generate_answer`, and the real Gemini judge, then writes a markdown report mirroring the retrieval baseline's structure.

**Tech Stack:** Python 3.11+ (existing `.venv`), google-genai (`gemini-3.8-flash`, JSON mode), existing `app.search.hybrid.search` + `app.search.answer.generate_answer` wiring, pytest.

**Spec:** `docs/superpowers/specs/2026-11-17-answer-eval-design.md`

## Global Constraints

- Judge model: `gemini-3.8-flash`, temperature 0, JSON mode (`response_mime_type="application/json"`).
- The judge sees exactly what the answer model saw: the top-5 contexts (full chunk text — `payload.text or snippet` — never the truncated 200-char snippet) and at most 3 image results, nothing else. Reuse `app.search.answer._image_parts` for image bytes (builder decision: reuse, not copy).
- Error semantics (spec builder-check 1): a failed search or an `answer_error` (the apology `generate_answer` returns after retries) counts as a failed case **in the rates**; a `judge_error` is excluded from the rates (denominator = `judged`, shown next to `cases`) and listed under ERRORS.
- Citation flags from `parse_citations` are display-only: they appear in the report and never change any score; `citations_ok` stays a judge verdict alone (spec builder-check 2).
- A refusal answer scores `relevant = false` — enforced as an instruction in the judge prompt (spec builder-check 3).
- Cases come from `data/golden_set.jsonl` unchanged — no new fields on golden cases.
- Read-only against the index: search only; no scroll, no mutation.
- Provider calls (answer + judge) use `with_retries(call, attempts=2, base_delay=0.5)`; `TimeoutError`/`ConnectionError` are wrapped in `TransientError` first, mirroring `app/search/answer.py`.
- No per-run randomness; judge temperature 0.
- CLI: `--top-k` (default 10; the answer consumes top 5), `--delay` (default 0), `--golden-set` (default `data/golden_set.jsonl`), `--out` (default `docs/superpowers/evaluations/YYYY-MM-DD-answer-baseline.md`).
- Report: same structure as the retrieval report — title, Generated date, Aggregate, Per-case table, ERRORS line.

## Review Focus

- A judge reply that is not valid JSON (prose, fenced, truncated) → explicit `judge_error` row, the run continues, and the rate denominator drops by one — never a crash, never a 0% or 100% miscount. Test: `test_judge_malformed_json_becomes_a_judge_error`.
- The answer model's apology (provider failure) must be an explicit failed case and must NOT be sent to the judge as if it were a real answer. Test: `test_answer_failure_counts_as_failed_case_without_judging`.
- The judge must not see information the answer model did not have: full chunk texts only (never the truncated snippet), the same ≤3 images, and no extra context. Tests: `test_judge_sees_the_full_chunk_text_the_answer_model_saw`, `test_judge_receives_the_same_image_results_capped_at_three`.
- A case whose search fails mid-run must not abort the remaining cases. Test: `test_search_failure_is_an_error_row_and_does_not_stop_the_run`.
- Citation flags must not leak into scores — a fake `[Nguồn 9]` stays visible in the report while `citations_ok` remains the judge's verdict. Test: `test_citation_flags_are_display_only`.

---

### Task 1: Pure answer-eval logic

**Files:**
- Create: `app/evaluation/answer_eval.py`
- Test: `tests/evaluation/test_answer_eval.py`

**Interfaces:**
- Consumes: nothing (stdlib only: `json`, `re`).
- Produces (Tasks 2–3 rely on these exact names):
  - `JUDGE_MODEL = "gemini-3.8-flash"`
  - `parse_citations(answer: str, n_sources: int) -> dict` → `{"any_citation": bool, "out_of_range": list[int]}` — matches `\[Nguồn X\]` case-insensitively (variant forms covered by IGNORECASE + optional inner whitespace).
  - `build_judge_prompt(question: str, answer: str, sources: list[str]) -> str` — sources are the full chunk texts; they are numbered `[Nguồn 1]`, `[Nguồn 2]`, … inside the prompt.
  - `parse_verdict(raw: str) -> dict` → `{"faithful": bool, "citations_ok": bool, "relevant": bool, "problem": str}`; raises `ValueError` when no JSON object is found, the JSON is invalid, or any of the three criteria is missing/not a bool; `problem` defaults to `""`.
  - `aggregate(rows: list[dict]) -> dict` → `{"cases", "judged", "faithful_rate", "citations_ok_rate", "relevant_rate", "answer_ok_rate", "errors": list[str]}`. `judged` = rows without a `judge_error` key; rates are over `judged` (an `answer_error`/search-error row has all criteria `False`, so it stays in the denominator); `errors` lists `"<id>: <judge_error or error>"` for every failed row.

- [ ] **Step 1: Write the failing tests**

Create `tests/evaluation/test_answer_eval.py`:

```python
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
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest tests/evaluation/test_answer_eval.py -q`
Expected: FAIL — `ModuleNotFoundError: No module named 'app.evaluation.answer_eval'`

- [ ] **Step 3: Implement `app/evaluation/answer_eval.py`**

Module docstring: "Pure answer-evaluation logic: citation parsing, judge prompt + verdict parsing, aggregation. No network."

Constants and functions with the exact signatures from Interfaces. Pin the judge prompt to this wording (Vietnamese, mirroring the answer system-instruction style; ends with the JSON-only instruction):

```text
Bạn là giám khảo chấm chất lượng câu trả lời dựa trên tài liệu. Bạn sẽ nhận được:
CÂU HỎI, CÂU TRẢ LỜI cần chấm, và các nguồn tài liệu đánh số [Nguồn 1], [Nguồn 2], ...
Chỉ dựa trên đúng các nguồn đã cho để chấm ba tiêu chí sau, mỗi tiêu chí true/false:

- "faithful": mọi ý khẳng định trong câu trả lời đều có căn cứ từ các nguồn.
- "citations_ok": mỗi trích dẫn [Nguồn X] thực sự hỗ trợ cho ý nó gắn vào, và không
  nguồn nào được trích dẫn mâu thuẫn với câu trả lời.
- "relevant": câu trả lời trả lời đúng câu hỏi đã hỏi. Nếu câu trả lời là một câu
  từ chối (kiểu "tài liệu không đủ thông tin...") thì chấm "relevant": false, vì
  mọi câu hỏi đều có căn cứ trong kho tài liệu.

Trả lời DUY NHẤT một đối tượng JSON, không thêm bất kỳ chữ nào khác:
{"faithful": true/false, "citations_ok": true/false, "relevant": true/false, "problem": "<một dòng ngắn nêu vấn đề, chuỗi rỗng nếu không có>"}
```

followed by `CÂU HỎI: {question}\n\nCÂU TRẢ LỜI:\n{answer}\n\nNGUỒN TÀI LIỆU:\n{numbered sources}`.

`parse_verdict` approach: strip whitespace, take `text[text.find("{"):text.rfind("}") + 1]` (this handles fenced JSON and stray prose), `json.loads` it (a `JSONDecodeError` is a `ValueError` subclass), then validate the three criteria with `isinstance(..., bool)`; coerce `problem` with `str(obj.get("problem", ""))`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m pytest tests/evaluation/test_answer_eval.py -q`
Expected: PASS (13 tests)

- [ ] **Step 5: Commit**

```bash
git add app/evaluation/answer_eval.py tests/evaluation/test_answer_eval.py
git commit -m "feat: pure answer-eval logic — citations, judge parsing, aggregate

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

---

### Task 2: Measurement core — run, score, report

**Files:**
- Create: `scripts/measure_answers.py` (module-level logic only; `main()`/wiring comes in Task 3)
- Test: `tests/evaluation/test_measure_answers.py`

**Interfaces:**
- Consumes (Task 1): `parse_citations`, `parse_verdict`, `aggregate`.
- Consumes (existing code): `app.evaluation.retrieval_eval.GoldenCase`; `app.search.answer.AnswerResult`, `MAX_CONTEXT_SNIPPETS` (5), `MAX_CONTEXT_IMAGES` (3).
- Produces (Task 3 relies on these):
  - `_excerpt(text: str, limit: int) -> str` — collapse whitespace (`" ".join(text.split())`), truncate to `limit`.
  - `_select_context(results: list) -> tuple[list[str], list]` — the exact context the answer model saw: top-5 `payload.text or snippet` texts, and the image results (`payload.content_type == "image"`) among the top-5, capped at 3. Accepts SearchResult-like objects or raw payload dicts (use `getattr(result, "payload", None) or result`).
  - `ANSWER_FAILURE_MARK = "Xin lỗi, hệ thống đang gặp sự cố"`, `ANSWER_EXCERPT_CHARS = 120`, `QUESTION_EXCERPT_CHARS = 60`, `PROBLEM_EXCERPT_CHARS = 100`.
  - `run_measurement(cases, search_fn, answer_fn, judge_fn, top_k: int = 10, delay_seconds: float = 0.0) -> tuple[list[dict], dict]` where:
    - `search_fn(query: str, top_k: int) -> list` (SearchResult-like; may raise),
    - `answer_fn(query: str, results: list) -> AnswerResult` (contract: never raises; failure = answer text starting with `ANSWER_FAILURE_MARK`),
    - `judge_fn(question: str, answer: str, source_texts: list[str], image_results: list) -> str` (raw judge reply; may raise).
  - Pinned row schema: a judged row is `{"id", "question", "answer", "faithful", "citations_ok", "relevant", "answer_ok", "problem"}` plus optional `flags: list[str]` (`"OUT-OF-RANGE [Nguồn 9]"` / `"NO-CITATION"`); a search/answer failure row is the same with all criteria `False` and an `error: str`; a judge failure row is `{"id", "question", "answer", "judge_error": str, "problem": "judge_error: …"}` with no criteria keys.
  - `format_report(rows: list[dict], summary: dict, generated_at: str) -> str` — markdown: `# Answer baseline`, `Generated:`, `## Aggregate` (`Cases`, `Judged (judge errors excluded from rates)`, the four `*_rate` lines at `:.3f`, an `ERRORS (n): id: msg; …` line when any), `## Per case` table with columns `| id | question | answer | faithful | cites | relevant | ok | flags | problem |` (excerpts applied; `yes`/`no` cells; `-` for empty flags).

- [ ] **Step 1: Write the failing tests**

Create `tests/evaluation/test_measure_answers.py`:

```python
"""Tests for the answer measurement script (no network)."""
from __future__ import annotations

import json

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
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest tests/evaluation/test_measure_answers.py -q`
Expected: FAIL — `ModuleNotFoundError: No module named 'scripts.measure_answers'`

- [ ] **Step 3: Implement the measurement core in `scripts/measure_answers.py`**

Module docstring: "Measure the production answer layer over the golden set with a source-grounded Gemini judge. (Wiring lives in main(); this module's logic is unit-tested without network.)" Imports at top: `argparse`, `json` (only if needed), `from datetime import date`, `from pathlib import Path`, `from time import sleep`; from `app.evaluation.answer_eval` import `aggregate, parse_citations, parse_verdict`; from `app.evaluation.retrieval_eval` import `GoldenCase`; from `app.search.answer` import `AnswerResult, MAX_CONTEXT_IMAGES, MAX_CONTEXT_SNIPPETS`.

`_select_context` per Interfaces (top-5 full texts + image results from the same slice, capped at 3).

`run_measurement` per Interfaces, pacing with `sleep(delay_seconds)` between cases (index > 0), one row per case, never crashing:
1. `results = search_fn(...)` — on exception: `_failed_row(base, f"search failed: {type(exc).__name__}: {exc}")`.
2. `answer = answer_fn(...)` — same guard (`answer failed: …`). If `answer.answer.startswith(ANSWER_FAILURE_MARK)`: `_failed_row(base, "answer generation failed")` but with `answer` set to the excerpt of the apology.
3. `source_texts, image_results = _select_context(results)`; compute citation flags via `parse_citations(answer.answer, len(source_texts))` → `flags` list (`"OUT-OF-RANGE [Nguồn 9]"` with the sorted numbers, `"NO-CITATION"`); flags never touch the verdict.
4. `verdict = parse_verdict(judge_fn(...))` — on any exception: judge-error row per the pinned schema (`judge_error: f"{type(exc).__name__}: {exc}"`, `problem: f"judge_error: {exc}"`).
5. Judged row per the pinned schema, `answer_ok = faithful and citations_ok and relevant`, `answer` = excerpt.

Module-level helper `_failed_row(base: dict, message: str) -> dict` returns the all-`False` error row (used by both failure paths).

`format_report` per Interfaces.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m pytest tests/evaluation/test_measure_answers.py tests/evaluation/test_answer_eval.py -q`
Expected: PASS (24 tests)

- [ ] **Step 5: Commit**

```bash
git add scripts/measure_answers.py tests/evaluation/test_measure_answers.py
git commit -m "feat: answer measurement core — run, score, report

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

---

### Task 3: Production wiring, CLI, report output

**Files:**
- Modify: `scripts/measure_answers.py` (append `main()` + wiring below the Task 2 code)
- Modify: `README.md` (Diagnostics section, last paragraph)
- Test: full suite (no new network tests — wiring follows the `measure_retrieval.py` house pattern)

**Interfaces:**
- Consumes (Task 2): `run_measurement`, `format_report`.
- Consumes (existing code): `scripts.measure_retrieval._production_search_fn` (imported across modules on purpose: one copy of the production wiring so the retrieval and answer baselines cannot drift); `app.search.answer.generate_answer` (passed directly — its signature `(query, results)` with default real client and `DEFAULT_IMAGES_DIR` matches `answer_fn`); `app.evaluation.answer_eval.JUDGE_MODEL, build_judge_prompt`; `app.evaluation.retrieval_eval.load_golden_set`; `app.core.config.get_settings`; `app.core.retry.TransientError, with_retries`; `app.search.answer._image_parts, DEFAULT_IMAGES_DIR`; `google.genai` client.
- Produces: `main()` — the runnable entry point `python -m scripts.measure_answers`.

- [ ] **Step 1: Add `_production_judge_fn(images_dir: Path | None = None)` to `scripts/measure_answers.py`**

Closure returning `judge_fn(question, answer, source_texts, image_results) -> str`:
1. `prompt = build_judge_prompt(question, answer, source_texts)`; `parts = [types.Part.from_text(text=prompt)]` then `parts.extend(_image_parts(image_results, images_dir or DEFAULT_IMAGES_DIR))`.
2. `call()` invokes `client.models.generate_content(model=JUDGE_MODEL, contents=[types.Content(role="user", parts=parts)], config=types.GenerateContentConfig(temperature=0, response_mime_type="application/json"))`, raising `TransientError` for `TimeoutError`/`ConnectionError` and `ValueError("empty judge reply")` on empty text — mirroring `app/search/answer.py`.
3. Returns `with_retries(call, attempts=2, base_delay=0.5)`.
Client: `genai.Client(api_key=get_settings().gemini_api_key)`. All imports inside the function (house pattern from `measure_retrieval._production_search_fn`).

- [ ] **Step 2: Add `main()`**

argparse with the four flags and defaults from Global Constraints (`--out` default `docs/superpowers/evaluations/{date.today().isoformat()}-answer-baseline.md`). Flow: load cases (`load_golden_set`), `SystemExit` on an empty set; `run_measurement(cases, _production_search_fn(), generate_answer, _production_judge_fn(), top_k=args.top_k, delay_seconds=args.delay)`; `format_report(rows, summary, date.today().isoformat())`; print + `args.out.write_text(report, encoding="utf-8")` with `args.out.parent.mkdir(parents=True, exist_ok=True)`.

- [ ] **Step 3: Verify imports and the full suite**

Run: `python -c "from scripts.measure_answers import main, _production_judge_fn, run_measurement, format_report"`
Expected: no output, exit 0

Run: `python -m pytest -q`
Expected: all tests pass — no existing test may break

- [ ] **Step 4: Update README Diagnostics**

In `README.md`, extend the Diagnostics paragraph (after the sentence pointing at `docs/superpowers/evaluations/2026-11-17-retrieval-baseline.md`) with:

```text
Answer quality (faithfulness, citations, relevance) is measured by a
source-grounded LLM judge over the same golden set — run
`python scripts/measure_answers.py --delay 5`.
```

- [ ] **Step 5: Commit**

```bash
git add scripts/measure_answers.py README.md
git commit -m "feat: answer measurement wiring, CLI and README pointer

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
```

---

## Post-implementation (human's role, per the spec)

1. Run `python scripts/measure_answers.py --delay 5` (Jina rate limits; ~27 cases × judge + answer calls).
2. Read `docs/superpowers/evaluations/<date>-answer-baseline.md` together: the four rates plus the `problem` note of every case that failed any criterion.
3. Decide whether the baseline is acceptable and what to change next (answer prompt, citation format, context assembly).
