"""Tests for golden set loading and source matching."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.evaluation.retrieval_eval import (
    GoldenCase,
    aggregate,
    load_golden_set,
    rank_case,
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


def test_rank_case_does_not_claim_a_source_is_missing() -> None:
    case = _case([{"filename": "book.pdf", "chunk_index": 2}])
    ranked = [{"filename": "other.pdf", "chunk_index": 0, "content_type": "markdown"}]

    row = rank_case(case, ranked)

    assert "missing_source" not in row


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
