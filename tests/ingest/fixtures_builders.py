"""Fixture builders for parse tests: synthetic PDF/DOCX generated on the fly."""
from __future__ import annotations

import pytest


@pytest.fixture
def txt_file(tmp_path):
    path = tmp_path / "sample.txt"
    path.write_text(
        "Hóa học hữu cơ là môn học về hợp chất carbon.\n"
        "Organic chemistry studies carbon compounds.\n",
        encoding="utf-8",
    )
    return path


@pytest.fixture
def pdf_file(tmp_path):
    import pymupdf

    path = tmp_path / "sample.pdf"
    doc = pymupdf.open()
    page = doc.new_page()
    # insert_htmlbox embeds full Unicode (helv/Latin-1 would drop diacritics)
    page.insert_htmlbox(
        pymupdf.Rect(50, 50, 500, 120),
        "<h1>Chapter 1: Hybrid Retrieval</h1>"
        "<p>Dense vectors fuse with sparse signals through RRF.</p>",
    )
    page2 = doc.new_page()
    page2.insert_htmlbox(
        pymupdf.Rect(50, 50, 500, 120),
        "<h1>Chapter 2: Vietnamese tokenization</h1>"
        "<p>Tìm kiếm lai kết hợp vector dày và vector thưa.</p>",
    )
    doc.save(path)
    doc.close()
    return path


@pytest.fixture
def docx_file(tmp_path):
    import docx

    path = tmp_path / "sample.docx"
    document = docx.Document()
    document.add_heading("Overview", level=1)
    document.add_paragraph("The service ingests syllabi in English and Vietnamese.")
    document.add_heading("Details", level=2)
    document.add_paragraph("Chunks target roughly 700 tokens with overlap.")
    document.save(path)
    return path


@pytest.fixture
def corrupt_pdf(tmp_path):
    path = tmp_path / "corrupt.pdf"
    path.write_bytes(b"%PDF-1.4 this is not a real pdf body \x00\x01\x02")
    return path


@pytest.fixture
def unsupported_file(tmp_path):
    path = tmp_path / "sample.exe"
    path.write_bytes(b"MZ\x90\x00 binary blob")
    return path
