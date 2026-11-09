"""Document parsing: TXT direct read, PDF/DOCX via Docling, typed parse errors."""
from __future__ import annotations

import pathlib
from dataclasses import dataclass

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
class ParsedDocument:
    filename: str
    sections: list[ParsedSection]
    images: list[ExtractedImage]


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
        return ParsedDocument(
            filename=path.name,
            sections=sections,
            images=[],
        )
    except DocumentParseError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise DocumentParseError(f"Failed to parse {suffix} file: {exc}") from exc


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