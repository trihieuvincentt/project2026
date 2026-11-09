"""Structure-aware chunking with overlap, table/code integrity, language labels."""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

from app.core.identity import chunk_id, document_id
from app.ingest.parse import ParsedDocument

# Lightweight language detection.
# Base letters unique to Vietnamese OR any combining diacritic over a Latin
# letter (NFD) -> 'vi'. Combining marks cover every tone family (ế/ố/ứ/…)
# without enumerating them; within this service's en/vi scope, accented
# Latin text is Vietnamese.
_BASE_VIET_RE = re.compile(r"[ăâêôơưđĂÂÊÔƠƯĐ]", re.IGNORECASE)


def detect_language(text: str) -> str:
    """Classify text as 'vi', 'en', or 'unknown'. Never raises."""
    if _BASE_VIET_RE.search(text):
        return "vi"
    nfd = unicodedata.normalize("NFD", text)
    if any(unicodedata.combining(ch) for ch in nfd):
        # Accented Latin letters: Vietnamese within this service's scope.
        if any(ch.isalpha() or unicodedata.combining(ch) for ch in nfd):
            return "vi"
    letters = [ch for ch in text if ch.isalpha()]
    if letters:
        return "en"
    return "unknown"


@dataclass
class Chunk:
    id: object  # UUID; typed loosely to avoid import cycle noise in dataclass repr
    doc_id: object
    chunk_index: int
    text: str
    page: int | None
    section: str | None
    content_type: str
    language: str  # "en" | "vi" | "unknown"
    image_refs: list[str] = field(default_factory=list)


def chunk_document(
    parsed: ParsedDocument,
    filename: str,
    target_tokens: int = 700,
    overlap_ratio: float = 0.10,
) -> list[Chunk]:
    """Chunk a parsed document into deterministic, structure-aware chunks.

    - Text chunks target ~target_tokens whitespace-tokens with ~overlap_ratio
      overlap between consecutive chunks.
    - Tables (|...| blocks) and code fences are kept whole when they fit;
      oversized tables split only at row boundaries; oversized code fences are
      kept whole (code integrity wins over size).
    - Image refs attach to the first chunk derived from the document.
    """
    doc_id = document_id(filename)
    chunks: list[Chunk] = []
    image_refs = [img.name for img in parsed.images]

    flat_index = 0

    def emit(text: str, content_type: str, page: int | None, section: str | None) -> None:
        nonlocal flat_index
        text = text.strip()
        if not text:
            return
        chunks.append(
            Chunk(
                id=chunk_id(doc_id, flat_index),
                doc_id=doc_id,
                chunk_index=flat_index,
                text=text,
                page=page,
                section=section,
                content_type=content_type,
                language=detect_language(text),
                image_refs=list(image_refs) if flat_index == 0 else [],
            )
        )
        flat_index += 1

    for sec in parsed.sections:
        if sec.content_type == "table" or _is_table(sec.text):
            _emit_table(sec, target_tokens, emit)
        elif _is_code_fence(sec.text):
            emit(sec.text, "code", sec.page, sec.section)
        else:
            _emit_prose(sec, target_tokens, overlap_ratio, emit)

    return chunks


# --- helpers --------------------------------------------------------------


def _is_table(text: str) -> bool:
    lines = [ln for ln in text.strip().splitlines() if ln.strip()]
    if len(lines) < 2:
        return False
    pipe_lines = sum(1 for ln in lines if ln.strip().startswith("|"))
    return pipe_lines >= max(2, len(lines) - 1)


def _is_code_fence(text: str) -> bool:
    stripped = text.strip()
    return stripped.startswith("```") and stripped.endswith("```") and "\n" in stripped


def _emit_table(sec, target_tokens: int, emit) -> None:
    lines = sec.text.strip().splitlines()
    if not lines:
        return
    current: list[str] = []
    current_tokens = 0
    for line in lines:
        line_tokens = len(line.split())
        if current and current_tokens + line_tokens > target_tokens:
            emit("\n".join(current), "table", sec.page, sec.section)
            current, current_tokens = [], 0
        current.append(line)
        current_tokens += line_tokens
    if current:
        emit("\n".join(current), "table", sec.page, sec.section)


def _emit_prose(sec, target_tokens: int, overlap_ratio: float, emit) -> None:
    words = sec.text.split()
    if len(words) <= target_tokens:
        emit(sec.text, sec.content_type, sec.page, sec.section)
        return

    overlap = max(1, int(target_tokens * overlap_ratio))
    step = target_tokens - overlap
    for start in range(0, len(words), step):
        window = words[start : start + target_tokens]
        emit(" ".join(window), sec.content_type, sec.page, sec.section)
        if start + target_tokens >= len(words):
            break
