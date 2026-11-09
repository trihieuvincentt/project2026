"""Run the Docling parsing spike on user-provided sample files.

Usage:
    python scripts/evaluate_parsing.py path/to/file1.pdf path/to/file2.docx

Emits a local markdown report to docs/superpowers/evaluations/ingest-spike-report.md.
User documents are never uploaded anywhere — parsing is local (Docling).
"""
from __future__ import annotations

import sys
from pathlib import Path

from app.ingest.parse import DocumentParseError, parse_document
from scripts.evaluation_helpers import evaluate_parsing, summarize_report

REPORT_PATH = Path("docs/superpowers/evaluations/ingest-spike-report.md")


def main(argv: list[str]) -> int:
    if not argv:
        print("Usage: python scripts/evaluate_parsing.py <file> [<file> ...]")
        return 2

    reports: list[str] = []
    failures: list[str] = []
    for arg in argv:
        path = Path(arg)
        if not path.exists():
            failures.append(f"{arg}: file not found")
            continue
        try:
            parsed = parse_document(path)
        except DocumentParseError as exc:
            failures.append(f"{arg}: {exc}")
            continue
        reports.append(summarize_report(evaluate_parsing(parsed)))

    lines: list[str] = ["# Ingest spike report", ""]
    lines.extend(reports)
    if failures:
        lines.append("## Failures")
        lines.extend(f"- {f}" for f in failures)
        lines.append("")

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")
    print(f"Report written to {REPORT_PATH}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
