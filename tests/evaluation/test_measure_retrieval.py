"""Tests for the retrieval measurement script."""
from __future__ import annotations

import json
from pathlib import Path

from app.evaluation.retrieval_eval import GoldenCase
from scripts.measure_retrieval import format_report, run_measurement


def _write_golden_set(path: Path) -> Path:
    case = {
        "id": "g1", "question": "q1", "language": "en", "kind": "text",
        "expected": [{"filename": "a.pdf", "chunk_index": 0}],
        "acceptable": [], "notes": "",
    }
    path.write_text(json.dumps(case, ensure_ascii=False) + "\n", encoding="utf-8")
    return path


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


def test_run_measurement_flags_a_source_absent_from_the_index() -> None:
    def fake_search(query, top_k=10, **kwargs):
        return [{"filename": "z.pdf", "chunk_index": 9, "content_type": "markdown"}]

    rows, summary = run_measurement(
        [_case("g1", 0)], fake_search, existing_keys={"a.pdf#chunk:5"}
    )

    assert rows[0]["missing_source"] == "a.pdf#chunk:0"
    assert summary["missing_sources"] == ["g1"]


def test_run_measurement_does_not_flag_an_existing_source_as_missing() -> None:
    def fake_search(query, top_k=10, **kwargs):
        return [{"filename": "z.pdf", "chunk_index": 9, "content_type": "markdown"}]

    rows, summary = run_measurement(
        [_case("g1", 0)], fake_search, existing_keys={"a.pdf#chunk:0"}
    )

    assert "missing_source" not in rows[0]
    assert summary["missing_sources"] == []


def test_run_measurement_survives_a_failing_case() -> None:
    def flaky_search(query, top_k=10, **kwargs):
        if query == "qg2":
            raise RuntimeError("provider hiccup")
        return [{"filename": "a.pdf", "chunk_index": 0, "content_type": "markdown"}]

    rows, summary = run_measurement([_case("g1", 0), _case("g2", 0)], flaky_search)

    assert len(rows) == 2
    assert "provider hiccup" in rows[1]["error"]
    assert summary["cases"] == 2
    assert summary["recall@3"] == 0.5


def test_run_measurement_paces_requests_with_delay(monkeypatch) -> None:
    sleeps: list[float] = []
    monkeypatch.setattr("scripts.measure_retrieval.sleep", sleeps.append)

    def ok_search(query, top_k=10, **kwargs):
        return [{"filename": "a.pdf", "chunk_index": 0, "content_type": "markdown"}]

    run_measurement(
        [_case("g1", 0), _case("g2", 0), _case("g3", 0)],
        ok_search,
        delay_seconds=5.0,
    )

    assert sleeps == [5.0, 5.0]  # between cases only, not after the last


def test_run_measurement_skips_delay_when_unset(monkeypatch) -> None:
    sleeps: list[float] = []
    monkeypatch.setattr("scripts.measure_retrieval.sleep", sleeps.append)

    def ok_search(query, top_k=10, **kwargs):
        return [{"filename": "a.pdf", "chunk_index": 0, "content_type": "markdown"}]

    run_measurement([_case("g1", 0), _case("g2", 0)], ok_search)

    assert sleeps == []


def test_format_report_lists_errored_cases() -> None:
    rows = [
        {"id": "g1", "hit": True, "rank": 1, "question": "q1", "expected": "a.pdf#chunk:0"},
        {"id": "g2", "hit": False, "rank": None, "question": "q2",
         "expected": "a.pdf#chunk:1", "error": "provider hiccup"},
    ]
    summary = {"cases": 2, "recall@3": 0.5, "recall@5": 0.5, "mrr": 0.5, "missing_sources": []}

    report = format_report(rows, summary, generated_at="2026-11-11")

    assert "provider hiccup" in report


def test_format_report_contains_table_and_metrics() -> None:
    rows = [{"id": "g1", "hit": True, "rank": 2, "question": "q1", "expected": "a.pdf#chunk:0"}]
    summary = {"cases": 1, "recall@3": 1.0, "recall@5": 1.0, "mrr": 0.5, "missing_sources": []}

    report = format_report(rows, summary, generated_at="2026-11-11")

    assert "# Retrieval baseline" in report
    assert "g1" in report
    assert "recall@3" in report
    assert "2026-11-11" in report


def test_main_wires_providers_and_writes_report(tmp_path, monkeypatch) -> None:
    """main() must resolve its own wiring names and produce the report file."""
    from scripts.measure_retrieval import main

    golden = _write_golden_set(tmp_path / "golden_set.jsonl")
    out = tmp_path / "report.md"
    monkeypatch.setattr(
        "sys.argv",
        ["measure_retrieval.py", "--golden-set", str(golden), "--out", str(out)],
    )

    class FakeClient:
        def scroll(self, **kwargs):
            assert "scroll_filter" not in kwargs, (
                "scroll must not filter: the collection has no payload index "
                "for content_type, and the measurement stays read-only"
            )
            return [], None

    monkeypatch.setattr("app.core.config.get_settings", lambda: object())
    monkeypatch.setattr("app.core.qdrant.get_qdrant_client", lambda settings: FakeClient())
    monkeypatch.setattr(
        "scripts.measure_retrieval._production_search_fn",
        lambda: (lambda query, top_k: [
            {"filename": "a.pdf", "chunk_index": 0, "content_type": "markdown"}
        ]),
    )

    main()

    assert "# Retrieval baseline" in out.read_text(encoding="utf-8")
