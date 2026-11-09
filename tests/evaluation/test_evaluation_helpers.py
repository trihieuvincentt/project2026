"""Tests for deterministic parse-evaluation helpers."""
from __future__ import annotations

from pathlib import Path

import pytest

from app.ingest.parse import ParsedDocument, ParsedSection
from scripts.evaluation_helpers import evaluate_parsing, summarize_report


def make_doc() -> ParsedDocument:
    return ParsedDocument(
        filename="sample.pdf",
        sections=[
            ParsedSection(text="Intro paragraph text.", page=1, section=None, content_type="text"),
            ParsedSection(
                text="| a | b |\n|---|---|\n| 1 | 2 |",
                page=2,
                section="Data",
                content_type="markdown",
            ),
            ParsedSection(text="```python\nx = 1\n```", page=2, section="Code", content_type="markdown"),
        ],
        images=[],
    )


def test_evaluate_parsing_counts_extracts_deterministically() -> None:
    report = evaluate_parsing(make_doc())

    assert report["filename"] == "sample.pdf"
    assert report["section_count"] == 3
    assert report["table_count"] == 1
    assert report["code_block_count"] == 1
    assert report["image_count"] == 0
    assert report["char_count"] > 0
    assert report["page_range"] == (1, 2)


def test_report_is_deterministic() -> None:
    assert evaluate_parsing(make_doc()) == evaluate_parsing(make_doc())


def test_summarize_report_emits_markdown_lines() -> None:
    report = evaluate_parsing(make_doc())
    md = summarize_report(report)
    assert "sample.pdf" in md
    assert "table" in md.lower()
