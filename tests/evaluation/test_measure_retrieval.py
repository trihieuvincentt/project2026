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
