# Golden Set + Retrieval Measurement Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A curated, human-approved golden set of question → correct-source pairs, plus a script that measures the real production retrieval pipeline against it (recall@3, recall@5, MRR) and writes a dated baseline report.

**Architecture:** Pure logic (case loading, matching, metrics) lives in `app/evaluation/retrieval_eval.py` and is unit-tested without any network. Two thin scripts wire the live providers: one proposes candidate questions from the indexed corpus (Gemini), the other runs the production search over every case and reports. The golden set itself is a JSONL file under `data/` that the human curates.

**Tech Stack:** Python 3.12, google-genai (`gemini-3.8-flash`), the existing `app.search.hybrid.search` wiring, pytest.

**Spec:** `docs/superpowers/specs/2026-11-11-golden-set-design.md`

## Global Constraints

- Golden set file: `data/golden_set.jsonl`, one JSON object per line, UTF-8, no trailing commas, blank lines skipped.
- A case references sources by `(filename, chunk_index)` for text chunks and `(filename, image_ref)` for image points — never by UUID alone.
- Every case in `data/golden_set.jsonl` is human-approved; AI output only ever lands in `data/golden_set_candidates.jsonl`.
- Measurement MUST use the production wiring: `search(query, top_k=..., translate_fn=translate_query_to_english, rerank_fn=rerank_hybrid)` — the same helpers `create_app` wires.
- The measurement script never mutates the index (read-only: scroll + search).
- Metrics reported: recall@3, recall@5, MRR, plus a per-case table.
- Reports are written to `docs/superpowers/evaluations/YYYY-MM-DD-retrieval-baseline.md` (dated by run date).

## Review Focus

- A golden case whose expected source no longer exists in the index (document deleted or re-chunked) → the case is reported as **MISSING SOURCE**, not silently counted as a miss.
- A question in a language the document does not contain (Vietnamese question, English document) → the translation path must run; the script must not score the untranslated query.
- A case with several equally correct sources (a fact stated in two chunks) → any one of them counts as a hit; MRR uses the best rank.
- An image case → the expected source is an image point; the pipeline must return it among the ranked results, and the report must show whether the image was reached.
- The same question asked twice must produce identical rankings → no per-run randomness in the measurement path.

---

### Task 1: Golden case model and loader

**Files:**
- Create: `app/evaluation/__init__.py`, `app/evaluation/retrieval_eval.py`
- Test: `tests/evaluation/test_retrieval_eval.py`

**Interfaces:**
- Consumes: nothing (stdlib only: json, pathlib, dataclasses).
- Produces:
  - `@dataclass GoldenCase: id: str; question: str; language: str; kind: str; expected: list[dict]; acceptable: list[dict]; notes: str`
  - `load_golden_set(path: Path) -> list[GoldenCase]` — reads JSONL, skips blank lines, raises `ValueError` naming the offending line for malformed JSON or a missing required field.
  - `source_key(payload: dict) -> str` — the canonical comparison key for a retrieved payload: `f"{filename}#chunk:{chunk_index}"` for text chunks, `f"{filename}#image:{image_ref}"` for image points.

- [ ] **Step 1: Write the failing tests**

Create `tests/evaluation/test_retrieval_eval.py`:

```python
"""Tests for golden set loading and source matching."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.evaluation.retrieval_eval import (
    GoldenCase,
    load_golden_set,
    source_key,
)


def write_cases(path: Path, cases: list[dict]) -> Path:
    path.write_text(
        "\n".join(json.dumps(c, ensure_ascii=False) for c in cases) + "\n",
        encoding="utf-8",
    )
    return path


def test_load_golden_set_reads_cases(tmp_path: Path) -> None:
    path = write_cases(
        tmp_path / "g.jsonl",
        [
            {
                "id": "g01",
                "question": "Table 5-1 liệt kê những nhà cung cấp LLM nào?",
                "language": "vi",
                "kind": "text",
                "expected": [{"filename": "book.pdf", "chunk_index": 2}],
                "acceptable": [],
                "notes": "",
            },
            {
                "id": "g02",
                "question": "What does Figure 5-2 show?",
                "language": "en",
                "kind": "image",
                "expected": [{"filename": "book.pdf", "image_ref": "doc_p4_i0.png"}],
                "acceptable": [],
                "notes": "",
            },
        ],
    )

    cases = load_golden_set(path)

    assert [c.id for c in cases] == ["g01", "g02"]
    assert isinstance(cases[0], GoldenCase)
    assert cases[1].kind == "image"


def test_load_golden_set_skips_blank_lines(tmp_path: Path) -> None:
    path = tmp_path / "g.jsonl"
    path.write_text(
        "\n"
        + json.dumps({"id": "g1", "question": "q", "language": "en", "kind": "text",
                      "expected": [{"filename": "a.pdf", "chunk_index": 0}]})
        + "\n\n",
        encoding="utf-8",
    )
    assert len(load_golden_set(path)) == 1


def test_load_golden_set_reports_offending_line(tmp_path: Path) -> None:
    path = tmp_path / "g.jsonl"
    path.write_text('{"id": "g1"}\n', encoding="utf-8")

    with pytest.raises(ValueError) as exc:
        load_golden_set(path)

    assert "line 1" in str(exc.value)


def test_source_key_distinguishes_text_and_image() -> None:
    text = {"filename": "book.pdf", "chunk_index": 2, "content_type": "markdown"}
    image = {"filename": "book.pdf", "image_ref": "doc_p4_i0.png", "content_type": "image"}

    assert source_key(text) == "book.pdf#chunk:2"
    assert source_key(image) == "book.pdf#image:doc_p4_i0.png"
    assert source_key(text) != source_key(image)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `D:\python\python.exe -m pytest tests/evaluation/test_retrieval_eval.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'app.evaluation'`

- [ ] **Step 3: Implement the case model, loader, and key function**

`GoldenCase` is a plain dataclass with the six fields above. `load_golden_set` parses each non-blank line as JSON, requires `id`, `question`, `language`, `kind`, `expected` (list of dicts) and defaults `acceptable` to `[]` and `notes` to `""`; any parse error or missing field raises `ValueError(f"{path}: line {n}: {reason}")`. `source_key` returns `f"{filename}#image:{image_ref}"` when the payload has `content_type == "image"` (or has an `image_ref`), else `f"{filename}#chunk:{chunk_index}"`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `D:\python\python.exe -m pytest tests/evaluation/test_retrieval_eval.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add app/evaluation tests/evaluation/test_retrieval_eval.py
git commit -m "feat: golden set case model and loader"
```

---

### Task 2: Matching and metrics

**Files:**
- Modify: `app/evaluation/retrieval_eval.py`
- Test: `tests/evaluation/test_retrieval_eval.py`

**Interfaces:**
- Consumes: `GoldenCase`, `source_key` (Task 1).
- Produces:
  - `case_expected_keys(case: GoldenCase) -> set[str]` — keys of expected + acceptable sources.
  - `rank_case(case: GoldenCase, ranked_payloads: list[dict]) -> dict` — returns `{"id", "hit": bool, "rank": int | None, "expected_keys": [...]}`; `rank` is the 1-based position of the best matching retrieved source, `None` when nothing matched.
  - `aggregate(rows: list[dict], k_values: tuple[int, ...] = (3, 5)) -> dict` — returns `{"cases": n, "recall@3": float, "recall@5": float, "mrr": float, "missing_sources": [ids]}`; recall@k counts a case as hit when its best rank ≤ k; MRR averages `1/rank` over cases with a match (0 for misses).

- [ ] **Step 1: Write the failing tests**

Append to `tests/evaluation/test_retrieval_eval.py`:

```python
def _case(expected, acceptable=None) -> GoldenCase:
    return GoldenCase(
        id="g1", question="q", language="vi", kind="text",
        expected=expected, acceptable=acceptable or [], notes="",
    )


def test_rank_case_finds_expected_source() -> None:
    case = _case([{"filename": "book.pdf", "chunk_index": 2}])
    ranked = [
        {"filename": "other.pdf", "chunk_index": 0, "content_type": "markdown"},
        {"filename": "book.pdf", "chunk_index": 2, "content_type": "markdown"},
    ]

    row = rank_case(case, ranked)

    assert row["hit"] is True
    assert row["rank"] == 2


def test_rank_case_accepts_acceptable_source() -> None:
    case = _case(
        [{"filename": "book.pdf", "chunk_index": 2}],
        acceptable=[{"filename": "book.pdf", "chunk_index": 5}],
    )
    ranked = [{"filename": "book.pdf", "chunk_index": 5, "content_type": "markdown"}]

    assert rank_case(case, ranked)["hit"] is True


def test_rank_case_miss_returns_no_rank() -> None:
    case = _case([{"filename": "book.pdf", "chunk_index": 2}])
    ranked = [{"filename": "other.pdf", "chunk_index": 0, "content_type": "markdown"}]

    row = rank_case(case, ranked)

    assert row["hit"] is False
    assert row["rank"] is None


def test_aggregate_computes_recall_and_mrr() -> None:
    rows = [
        {"id": "g1", "hit": True, "rank": 1},
        {"id": "g2", "hit": True, "rank": 4},
        {"id": "g3", "hit": False, "rank": None},
    ]

    summary = aggregate(rows)

    assert summary["cases"] == 3
    assert summary["recall@3"] == pytest.approx(1 / 3)
    assert summary["recall@5"] == pytest.approx(2 / 3)
    assert summary["mrr"] == pytest.approx((1 + 0.25 + 0) / 3)


def test_aggregate_lists_missing_sources() -> None:
    rows = [
        {"id": "g1", "hit": False, "rank": None, "missing_source": "book.pdf#chunk:2"},
        {"id": "g2", "hit": True, "rank": 1},
    ]

    assert aggregate(rows)["missing_sources"] == ["g1"]
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `D:\python\python.exe -m pytest tests/evaluation/test_retrieval_eval.py -v`
Expected: FAIL — `ImportError: cannot import name 'rank_case'`

- [ ] **Step 3: Implement matching and aggregation**

`case_expected_keys` builds the union of expected and acceptable keys. `rank_case` walks `ranked_payloads` in order, computes `source_key(payload)` for each, and returns the first (i.e. best) rank whose key is in the expected set; when nothing matches, the row carries `"missing_source": ", ".join(sorted(expected_keys))`. `aggregate` computes recall@k as the fraction of cases with `rank is not None and rank <= k`, MRR as the mean of `1/rank` (0 for misses), and collects the ids of rows that carry a `missing_source`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `D:\python\python.exe -m pytest tests/evaluation/test_retrieval_eval.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add app/evaluation/retrieval_eval.py tests/evaluation/test_retrieval_eval.py
git commit -m "feat: golden set matching and retrieval metrics"
```

---

### Task 3: Question proposal script

**Files:**
- Create: `scripts/propose_golden_questions.py`
- Test: `tests/evaluation/test_propose_questions.py`

**Interfaces:**
- Consumes: `source_key` (Task 1) — used to label each proposed question with the source it came from.
- Produces:
  - `build_prompt(payload: dict) -> str` — the instruction asking Gemini for one question answerable ONLY from that chunk/caption, in the chunk's language, without naming the source.
  - `propose_questions(sources: list[dict], client=None) -> list[dict]` — one question per source; each result is `{"question": str, "filename": str, "chunk_index": int | None, "image_ref": str | None, "language": str}`; a failing source yields no entry (never raises).
  - `sample_sources(payloads: list[dict], limit: int) -> list[dict]` — deterministic spread across documents and content types (prefer chunks containing a table or an image reference).

- [ ] **Step 1: Write the failing tests**

Create `tests/evaluation/test_propose_questions.py`:

```python
"""Tests for golden-question proposal (provider call is faked)."""
from __future__ import annotations

from scripts.propose_golden_questions import (
    build_prompt,
    propose_questions,
    sample_sources,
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
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `D:\python\python.exe -m pytest tests/evaluation/test_propose_questions.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'scripts.propose_golden_questions'`

- [ ] **Step 3: Implement the proposal script**

`scripts/propose_golden_questions.py` must be importable as a module (add `scripts/__init__.py` if needed for the import path to resolve). `build_prompt` returns an instruction naming the source content and asking for ONE question in the source's language whose answer is in the content, explicitly saying "do not mention the source, the file name, or the section title in the question". `propose_questions` calls Gemini (`gemini-3.8-flash`, temperature 0.4) once per source, wraps transient errors with `with_retries(attempts=2)`, and skips any source that fails or returns empty text. `sample_sources` groups payloads by filename, takes an even spread across documents in a deterministic order (sorted by filename, then chunk_index), and prefers chunks whose text contains a table (`|`) or an `image_refs` entry.

- [ ] **Step 4: Run tests to verify they pass**

Run: `D:\python\python.exe -m pytest tests/evaluation/test_propose_questions.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add scripts/propose_golden_questions.py scripts/__init__.py tests/evaluation/test_propose_questions.py
git commit -m "feat: propose golden questions from the indexed corpus"
```

---

### Task 4: Measurement script and baseline report

**Files:**
- Create: `scripts/measure_retrieval.py`
- Test: `tests/evaluation/test_measure_retrieval.py`

**Interfaces:**
- Consumes: `load_golden_set`, `rank_case`, `aggregate`, `source_key` (Tasks 1–2); `app.search.hybrid.search`, `app.search.rerank.rerank_hybrid`, `app.search.translation.translate_query_to_english` (existing).
- Produces:
  - `run_measurement(cases, search_fn, top_k: int = 10) -> tuple[list[dict], dict]` — for each case, calls `search_fn(case.question, top_k=top_k)` and ranks the returned payloads; returns per-case rows and the aggregate.
  - `format_report(rows, summary, generated_at: str) -> str` — markdown report with a per-case table and the aggregate block.
  - `main()` — CLI: `--golden-set` (default `data/golden_set.jsonl`), `--top-k` (default 10), `--out` (default `docs/superpowers/evaluations/<date>-retrieval-baseline.md`).

- [ ] **Step 1: Write the failing tests**

Create `tests/evaluation/test_measure_retrieval.py`:

```python
"""Tests for the retrieval measurement script."""
from __future__ import annotations

from app.evaluation.retrieval_eval import GoldenCase
from scripts.measure_retrieval import format_report, run_measurement


def _case(cid: str, expected_chunk: int) -> GoldenCase:
    return GoldenCase(
        id=cid, question=f"q{cid}", language="en", kind="text",
        expected=[{"filename": "a.pdf", "chunk_index": expected_chunk}],
        acceptable=[], notes="",
    )


def test_run_measurement_ranks_each_case() -> None:
    def fake_search(query, top_k=10, **kwargs):
        return [
            {"filename": "a.pdf", "chunk_index": 1, "content_type": "markdown"},
            {"filename": "a.pdf", "chunk_index": 0, "content_type": "markdown"},
        ]

    rows, summary = run_measurement([_case("g1", 0)], fake_search, top_k=10)

    assert rows[0]["hit"] is True
    assert rows[0]["rank"] == 2
    assert summary["cases"] == 1


def test_run_measurement_reports_a_miss() -> None:
    def fake_search(query, top_k=10, **kwargs):
        return [{"filename": "z.pdf", "chunk_index": 9, "content_type": "markdown"}]

    rows, summary = run_measurement([_case("g1", 0)], fake_search, top_k=10)

    assert rows[0]["hit"] is False
    assert summary["recall@3"] == 0.0


def test_format_report_contains_table_and_metrics() -> None:
    rows = [{"id": "g1", "hit": True, "rank": 2, "question": "q1", "expected": "a.pdf#chunk:0"}]
    summary = {"cases": 1, "recall@3": 1.0, "recall@5": 1.0, "mrr": 0.5, "missing_sources": []}

    report = format_report(rows, summary, generated_at="2026-11-11")

    assert "# Retrieval baseline" in report
    assert "g1" in report
    assert "recall@3" in report
    assert "2026-11-11" in report
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `D:\python\python.exe -m pytest tests/evaluation/test_measure_retrieval.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'scripts.measure_retrieval'`

- [ ] **Step 3: Implement the measurement script**

`run_measurement(cases, search_fn, top_k=10)` calls `search_fn(case.question, top_k=top_k)` per case, maps each result payload to `source_key`, ranks with `rank_case`, and aggregates. `format_report` emits a markdown report: title, generation date, aggregate metrics (cases, recall@3, recall@5, MRR, missing sources), then a per-case table (id, question, expected source, rank, hit). `main()` wires the production search:

```python
search_fn = lambda query, top_k: hybrid_search(
    query, top_k=top_k, qdrant_client=client,
    translate_fn=translate_query_to_english, rerank_fn=rerank_hybrid,
)
```

loads the golden set from `--golden-set` (exit with a clear message if the file is missing or empty), runs the measurement, prints the same markdown to stdout, and writes it to `--out`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `D:\python\python.exe -m pytest tests/evaluation/test_measure_retrieval.py -v`
Expected: PASS

- [ ] **Step 5: Run the whole suite**

Run: `D:\python\python.exe -m pytest -q -p no:warnings`
Expected: PASS (all previous tests plus the new ones)

- [ ] **Step 6: Commit**

```bash
git add scripts/measure_retrieval.py tests/evaluation/test_measure_retrieval.py
git commit -m "feat: measure retrieval quality against the golden set"
```

---

## Manual steps (after Task 4 — the human's part)

1. `D:\python\python.exe scripts/propose_golden_questions.py --limit 30` →
   `data/golden_set_candidates.jsonl`
2. Review the candidates: keep, edit, or delete; target 15–20 cases, at least
   2 with `"kind": "image"`, a mix of `vi` and `en` questions. Save the kept
   lines as `data/golden_set.jsonl`.
3. `D:\python\python.exe scripts/measure_retrieval.py` → baseline report at
   `docs/superpowers/evaluations/<date>-retrieval-baseline.md`.
4. Read the report together and decide the recall@5 target for future work.
