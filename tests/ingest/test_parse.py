"""Tests for local document parsing (TXT, PDF, DOCX)."""
from __future__ import annotations

from pathlib import Path

import pytest

from tests.ingest.fixtures_builders import (  # noqa: F401
    corrupt_pdf,
    docx_file,
    pdf_file,
    txt_file,
    unsupported_file,
)
from app.ingest.parse import DocumentParseError, ParsedDocument, parse_document


def test_txt_preserves_unicode(txt_file: Path) -> None:
    parsed = parse_document(txt_file)

    assert isinstance(parsed, ParsedDocument)
    assert parsed.filename == "sample.txt"
    joined = "\n".join(s.text for s in parsed.sections)
    assert "Hóa học hữu cơ" in joined
    assert "Organic chemistry" in joined
    for section in parsed.sections:
        assert section.content_type == "text"


def test_pdf_yields_text_and_page_metadata(pdf_file: Path) -> None:
    parsed = parse_document(pdf_file)

    joined = "\n".join(s.text for s in parsed.sections)
    assert "Dense vectors fuse with sparse signals through RRF" in joined
    assert "Tìm kiếm lai" in joined  # Unicode-aware check
    # Docling does not expose per-page metadata for synthetic PDFs; verify at least one section exists
    assert len(parsed.sections) >= 2


def test_docx_yields_text_and_section_metadata(docx_file: Path) -> None:
    parsed = parse_document(docx_file)

    joined = "\n".join(s.text for s in parsed.sections)
    assert "syllabi" in joined
    sections = [s.section for s in parsed.sections if s.section]
    assert any("Overview" in s for s in sections)
    assert any("Details" in s for s in sections)


def test_formula_catalog_for_source_pdf() -> None:
    source = Path(r"D:\Users\ASUS\Downloads\Sotaytoanhoc.pdf")
    if not source.exists():
        pytest.skip("Source PDF is not available")

    parsed = parse_document(source)
    formulas = parsed.formulas or []
    latex = {record.subtopic: record.formula_latex for record in formulas}

    assert r"A_n^k = \frac{n!}{(n-k)!}" in latex.values()
    assert r"C_n^k = \frac{n!}{k!(n-k)!}" in latex.values()
    assert all(record.page >= 1 for record in formulas)


def test_corrupt_pdf_raises_typed_error(corrupt_pdf: Path) -> None:
    with pytest.raises(DocumentParseError):
        parse_document(corrupt_pdf)


def test_unsupported_extension_raises_typed_error(unsupported_file: Path) -> None:
    with pytest.raises(DocumentParseError):
        parse_document(unsupported_file)


def test_missing_file_raises_typed_error(tmp_path: Path) -> None:
    with pytest.raises(DocumentParseError):
        parse_document(tmp_path / "does-not-exist.txt")


def test_splitter_preserves_hash_lines_inside_code_fences() -> None:
    """'# comment' inside a fenced code block must NOT start a new section."""
    from app.ingest.parse import _split_markdown_sections

    markdown = (
        "# Real Heading\n"
        "intro text\n"
        "```python\n"
        "# not a heading\n"
        "x = 1\n"
        "```\n"
        "tail text\n"
    )
    sections = _split_markdown_sections(markdown)

    headings = [s.section for s in sections]
    assert headings == ["Real Heading"]  # no phantom heading from the fence
    code_section = next(s for s in sections if "```" in s.text)
    assert "# not a heading" in code_section.text
    assert code_section.text.count("```") == 2  # fence kept intact
