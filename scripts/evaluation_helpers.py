"""Deterministic parse-evaluation helpers used by the ingestion spike.

Outputs are pure functions of the ParsedDocument — no network, no external
files — so reports are reproducible and safe to keep in git.
"""
from __future__ import annotations

import re
from typing import Any

from app.ingest.parse import ParsedDocument

_TABLE_SEP_RE = re.compile(r"^\s*\|[-:| ]+\|\s*$", re.MULTILINE)
_CODE_FENCE_RE = re.compile(r"```")


def evaluate_parsing(doc: ParsedDocument) -> dict[str, Any]:
    """Produce a deterministic report summarizing a parsed document."""
    pages = [s.page for s in doc.sections if s.page is not None]
    page_range = (min(pages), max(pages)) if pages else None

    table_count = 0
    code_block_count = 0
    for s in doc.sections:
        if s.content_type == "table":
            table_count += 1
        if s.content_type == "markdown":
            # Each table has exactly one separator row (|---|---|)
            table_count += len(_TABLE_SEP_RE.findall(s.text))
            code_block_count += len(_CODE_FENCE_RE.findall(s.text)) // 2

    char_count = sum(len(s.text) for s in doc.sections)

    return {
        "filename": doc.filename,
        "section_count": len(doc.sections),
        "table_count": table_count,
        "code_block_count": code_block_count,
        "image_count": len(doc.images),
        "char_count": char_count,
        "page_range": page_range,
    }


def summarize_report(report: dict[str, Any]) -> str:
    """Render the evaluation report as Markdown lines."""
    lines = [
        f"# Parse evaluation: {report['filename']}",
        "",
        f"- Sections: {report['section_count']}",
        f"- Tables: {report['table_count']}",
        f"- Code blocks: {report['code_block_count']}",
        f"- Images: {report['image_count']}",
        f"- Characters: {report['char_count']}",
    ]
    pr = report["page_range"]
    lines.append(f"- Page range: {pr[0]}–{pr[1]}" if pr else "- Page range: n/a")
    lines.append("")
    return "\n".join(lines)
