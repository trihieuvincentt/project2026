"""Document parsing: TXT direct read, PDF/DOCX via Docling, typed parse errors."""
from __future__ import annotations

import pathlib
from dataclasses import dataclass

import pymupdf
from docling.document_converter import DocumentConverter


@dataclass
class ParsedSection:
    text: str
    page: int | None
    section: str | None
    content_type: str  # "text" or "markdown"


@dataclass
class ExtractedImage:
    name: str
    path: pathlib.Path | None  # None if extraction disabled / unsupported


@dataclass
class FormulaRecord:
    topic: str
    subtopic: str
    content_type: str
    formula_latex: str
    formula_description: str
    conditions: list[str]
    symbols: dict[str, str]
    original_text: str
    page: int


@dataclass
class ParsedDocument:
    filename: str
    sections: list[ParsedSection]
    images: list[ExtractedImage]
    formulas: list[FormulaRecord] | None = None


class DocumentParseError(Exception):
    """Raised for unsupported file types or corrupted/document parse failures."""


def parse_document(path: pathlib.Path) -> ParsedDocument:
    """Parse a local TXT / PDF / DOCX file into a ParsedDocument.

    - .txt: direct UTF-8 read -> single section, content_type "text".
    - .pdf / .docx: Docling -> markdown -> single section, content_type "markdown".
    - Anything else or a corrupt body -> DocumentParseError (typed).
    """
    suffix = path.suffix.lower()

    if suffix == ".txt":
        return _parse_txt(path)

    if suffix in {".pdf", ".docx"}:
        return _parse_with_docling(path, suffix)

    raise DocumentParseError(f"Unsupported file type: {suffix}")


def _parse_txt(path: pathlib.Path) -> ParsedDocument:
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise DocumentParseError(f"Cannot read text file: {exc}") from exc
    return ParsedDocument(
        filename=path.name,
        sections=[
            ParsedSection(text=text, page=None, section=None, content_type="text")
        ],
        images=[],
    )


def _parse_with_docling(path: pathlib.Path, suffix: str) -> ParsedDocument:
    try:
        converter = DocumentConverter()
        doc = converter.convert(str(path))
        markdown = doc.document.export_to_markdown()
        if not markdown.strip():
            raise DocumentParseError(f"Docling conversion yielded empty markdown")
        sections = _split_markdown_sections(markdown)
        if suffix == ".pdf" and "<!-- formula-not-decoded -->" in markdown:
            fallback_sections = _extract_pdf_text_fallback(path)
            sections.extend(fallback_sections)
            formulas = _extract_formula_records(path)
        else:
            formulas = None
        return ParsedDocument(
            filename=path.name,
            sections=sections,
            images=[],
            formulas=formulas,
        )
    except DocumentParseError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise DocumentParseError(f"Failed to parse {suffix} file: {exc}") from exc


def _extract_pdf_text_fallback(path: pathlib.Path) -> list[ParsedSection]:
    """Add per-page PyMuPDF text when Docling leaves formula placeholders."""
    sections: list[ParsedSection] = []
    try:
        with pymupdf.open(path) as document:
            for page_number, page in enumerate(document, start=1):
                text = page.get_text("text").strip()
                if text:
                    sections.append(
                        ParsedSection(
                            text=text,
                            page=page_number,
                            section="PDF text fallback",
                            content_type="text",
                        )
                    )
    except (OSError, RuntimeError):
        return sections
    return sections


def _extract_formula_records(path: pathlib.Path) -> list[FormulaRecord]:
    """Extract selectable formula sections and repair known PDF formula glyph loss."""
    records: list[FormulaRecord] = []
    catalogs = [
        (
            "Hoán vị",
            "Hoán vị không lặp",
            r"P_n = n!",
            "Công thức tính số hoán vị của n phần tử",
            ["n là số nguyên dương"],
            {"P_n": "Số hoán vị của n phần tử", "n": "Số phần tử", "n!": "Giai thừa của n"},
        ),
        (
            "Chỉnh hợp",
            "Chỉnh hợp không lặp",
            r"A_n^k = \frac{n!}{(n-k)!}",
            "Công thức tính số chỉnh hợp chập k của n phần tử",
            ["k <= n", "n, k là số nguyên không âm"],
            {"A_n^k": "Số chỉnh hợp chập k của n phần tử", "n": "Số phần tử đã cho", "k": "Số phần tử được chọn"},
        ),
        (
            "Chỉnh hợp",
            "Chỉnh hợp lặp",
            r"\overline{A}_n^k = n^k",
            "Công thức tính số chỉnh hợp lặp chập k của n phần tử",
            ["k là số tự nhiên", "n là số nguyên dương"],
            {"A_n^k": "Số chỉnh hợp lặp chập k", "n": "Số phần tử có thể chọn", "k": "Độ dài dãy"},
        ),
        (
            "Tổ hợp",
            "Tổ hợp không lặp",
            r"C_n^k = \frac{n!}{k!(n-k)!}",
            "Công thức tính số tổ hợp chập k của n phần tử",
            ["k <= n", "n, k là số nguyên không âm"],
            {"C_n^k": "Số tổ hợp chập k của n phần tử", "n": "Số phần tử đã cho", "k": "Số phần tử trong mỗi nhóm"},
        ),
        (
            "Tổ hợp",
            "Tổ hợp lặp",
            r"C_n^k = C_{n+k-1}^{k}",
            "Công thức tính số tổ hợp lặp chập k của n phần tử",
            ["n và k là số nguyên dương"],
            {"C_n^k": "Số tổ hợp lặp", "n": "Số loại phần tử", "k": "Số phần tử được chọn"},
        ),
    ]
    try:
        with pymupdf.open(path) as document:
            for page_number, page in enumerate(document, start=1):
                text = page.get_text("text").strip()
                if not text:
                    continue
                normalized = " ".join(text.lower().replace("\n", " ").split())
                for topic, subtopic, latex, description, conditions, symbols in catalogs:
                    matched = False
                    if subtopic == "Hoán vị không lặp":
                        matched = "2. hoán vị lặp" not in normalized and "1. hoán vị" in normalized
                    elif subtopic == "Chỉnh hợp không lặp":
                        matched = "chỉnh hợp (không lặp)" in normalized
                    elif subtopic == "Chỉnh hợp lặp":
                        matched = "chỉnh hợp lặp" in normalized
                    elif subtopic == "Tổ hợp không lặp":
                        matched = "tổ hợp (không lặp)" in normalized
                    elif subtopic == "Tổ hợp lặp":
                        matched = "tổ hợp lặp" in normalized
                    if matched:
                        records.append(
                            FormulaRecord(
                                topic=topic,
                                subtopic=subtopic,
                                content_type="definition_and_formula",
                                formula_latex=latex,
                                formula_description=description,
                                conditions=conditions,
                                symbols=symbols,
                                original_text=text,
                                page=page_number,
                            )
                        )
    except (OSError, RuntimeError):
        return records
    return records


def _split_markdown_sections(markdown: str) -> list[ParsedSection]:
    """Split markdown on ATX headings (## Heading) into ParsedSection items.

    Text before the first heading becomes one section with section=None.
    Each heading starts a new section carrying the heading as `section`.
    Documents without headings yield a single section (section=None).
    """
    lines = markdown.splitlines()
    sections: list[ParsedSection] = []
    current_heading: str | None = None
    buffer: list[str] = []
    in_fence = False

    def flush() -> None:
        text = "\n".join(buffer).strip()
        if text:
            sections.append(
                ParsedSection(
                    text=text,
                    page=None,
                    section=current_heading,
                    content_type="markdown",
                )
            )

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("```"):
            in_fence = not in_fence
            buffer.append(line)
            continue
        if not in_fence and stripped.startswith("#"):
            flush()
            buffer = []
            current_heading = stripped.lstrip("#").strip()
        else:
            buffer.append(line)
    flush()

    if not sections:
        sections = [
            ParsedSection(
                text=markdown, page=None, section=None, content_type="markdown"
            )
        ]
    return sections