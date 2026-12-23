"""Tests for structure-aware chunking with overlap and language labels."""
from __future__ import annotations

import pytest

from app.core.identity import chunk_id, document_id
from app.ingest.chunk import Chunk, chunk_document
from app.ingest.parse import ParsedDocument, ParsedSection


def make_doc(*texts: str, filename: str = "doc.txt") -> ParsedDocument:
    return ParsedDocument(
        filename=filename,
        sections=[
            ParsedSection(text=t, page=None, section=None, content_type="text")
            for t in texts
        ],
        images=[],
    )


def test_chunks_have_deterministic_ids() -> None:
    doc = make_doc("word " * 3000)  # forces multiple chunks
    filename = "long.txt"
    chunks1 = chunk_document(doc, filename)
    chunks2 = chunk_document(doc, filename)

    assert len(chunks1) > 1
    assert [c.id for c in chunks1] == [c.id for c in chunks2]
    expected_first = chunk_id(document_id(filename), 0)
    assert chunks1[0].id == expected_first


def test_chunks_target_tokens_with_overlap() -> None:
    text = " ".join(f"token{i}" for i in range(2000))
    chunks = chunk_document(make_doc(text), "long.txt", target_tokens=700)

    for c in chunks[:-1]:
        # Allow generous slack: between 50% and 130% of target
        count = len(c.text.split())
        assert 350 <= count <= 950
    # Overlap: consecutive chunks share trailing/leading words
    assert chunks[0].text.split()[-30:] != chunks[1].text.split()[:1]
    assert len(set(chunks[0].text.split()) & set(chunks[1].text.split())) > 0


def test_table_kept_whole_when_it_fits() -> None:
    table = "\n".join(
        ["| a | b |", "|---|---|"] + [f"| x{i} | y{i} |" for i in range(20)]
    )
    chunks = chunk_document(make_doc(table), "table.md", target_tokens=700)

    assert len(chunks) == 1
    assert chunks[0].content_type == "table"
    assert chunks[0].text == table


def test_oversized_table_splits_at_row_boundaries() -> None:
    rows = [f"| r{i} | {'v' * 40} |" for i in range(400)]
    table = "\n".join(["| k | v |", "|---|---|"] + rows)
    chunks = chunk_document(make_doc(table), "big_table.md", target_tokens=100)

    assert len(chunks) > 1
    # No chunk breaks a row in half: each chunk's lines are whole table rows
    for c in chunks:
        for line in c.text.splitlines():
            assert line.startswith("|") and line.endswith("|")


def test_code_fence_kept_intact() -> None:
    code = "```python\n" + "\n".join(f"x{i} = {i}" for i in range(50)) + "\n```"
    chunks = chunk_document(make_doc(code), "code.md", target_tokens=700)

    assert len(chunks) == 1
    assert chunks[0].content_type == "code"
    assert chunks[0].text.startswith("```python")
    assert chunks[0].text.endswith("```")


def test_english_and_vietnamese_language_labels() -> None:
    en = make_doc("The quick brown fox jumps over the lazy dog repeatedly.")
    vi = make_doc("Hóa học hữu cơ nghiên cứu các hợp chất của carbon.")
    unknown = make_doc("12345 67890 !!! ???")

    en_chunks = chunk_document(en, "en.txt")
    vi_chunks = chunk_document(vi, "vi.txt")
    un_chunks = chunk_document(unknown, "un.txt")

    assert en_chunks[0].language == "en"
    assert vi_chunks[0].language == "vi"
    assert un_chunks[0].language == "unknown"


def test_image_refs_attach_to_chunks() -> None:
    from app.ingest.parse import ExtractedImage

    doc = ParsedDocument(
        filename="doc.pdf",
        sections=[
            ParsedSection(text="intro text", page=1, section=None, content_type="text"),
            ParsedSection(text="more text", page=2, section=None, content_type="text"),
        ],
        images=[ExtractedImage(name="doc_p0_i0.png", path=None)],
    )
    chunks = chunk_document(doc, "doc.pdf")
    attached = [c for c in chunks if c.image_refs]
    assert len(attached) == 1
    assert attached[0].image_refs == ["doc_p0_i0.png"]
    # Refs attach to the first chunk by document order
    assert chunks.index(attached[0]) == 0


def test_chunk_fields_populated() -> None:
    chunks = chunk_document(make_doc("hello world"), "f.txt")
    c = chunks[0]
    assert isinstance(c, Chunk)
    assert c.doc_id == document_id("f.txt")
    assert c.chunk_index == 0
    assert c.text == "hello world"
    assert c.page is None
    assert c.section is None
    assert c.image_refs == []


def test_formula_metadata_is_attached_to_complete_chunk() -> None:
    from app.ingest.parse import FormulaRecord

    formula = FormulaRecord(
        topic="Chỉnh hợp",
        subtopic="Chỉnh hợp không lặp",
        content_type="definition_and_formula",
        formula_latex=r"A_n^k = \frac{n!}{(n-k)!}",
        formula_description="Công thức tính chỉnh hợp không lặp",
        conditions=["k <= n"],
        symbols={"A_n^k": "Số chỉnh hợp", "n": "Số phần tử", "k": "Số phần tử được chọn"},
        original_text="Số chỉnh hợp chập k",
        page=3,
    )
    doc = ParsedDocument(
        filename="math.pdf",
        sections=[
            ParsedSection(
                text="Chỉnh hợp không lặp: số chỉnh hợp chập k của n phần tử.",
                page=3,
                section="Chỉnh hợp",
                content_type="markdown",
            )
        ],
        images=[],
        formulas=[formula],
    )

    chunk = chunk_document(doc, "math.pdf")[0]

    assert chunk.topic == "Chỉnh hợp"
    assert chunk.subtopic == "Chỉnh hợp không lặp"
    assert chunk.formula_latex == r"A_n^k = \frac{n!}{(n-k)!}"
    assert chunk.conditions == ["k <= n"]
    assert "Trang nguồn: 3" in chunk.text
