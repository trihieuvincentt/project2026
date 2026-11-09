"""Tests for optional image extraction from PDF/DOCX."""
from __future__ import annotations

from pathlib import Path

import pytest

from app.ingest.images import extract_images


@pytest.fixture
def pdf_with_image(tmp_path):
    import pymupdf

    path = tmp_path / "with_image.pdf"
    doc = pymupdf.open()
    page = doc.new_page(width=300, height=300)
    # 4x4 red square as an embedded image
    pix = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 4, 4))
    pix.set_rect(pix.irect, (255, 0, 0))
    page.insert_image(pymupdf.Rect(50, 50, 100, 100), pixmap=pix)
    page.insert_text((72, 200), "Page with an embedded image")
    doc.save(path)
    doc.close()
    return path


def test_extract_images_from_pdf(pdf_with_image: Path, tmp_path: Path) -> None:
    out_dir = tmp_path / "images"
    images = extract_images(pdf_with_image, out_dir=out_dir)

    assert len(images) >= 1
    for image in images:
        assert image.path is not None and image.path.exists()
        # Generated safe name lives inside out_dir
        assert image.path.parent == out_dir
        assert ".." not in image.name
        assert "/" not in image.name and "\\" not in image.name


def test_disabled_extraction_returns_empty_list(pdf_with_image: Path, tmp_path: Path) -> None:
    images = extract_images(pdf_with_image, out_dir=tmp_path / "images", enabled=False)
    assert images == []


def test_txt_has_no_images(tmp_path: Path) -> None:
    txt = tmp_path / "plain.txt"
    txt.write_text("just text", encoding="utf-8")
    images = extract_images(txt, out_dir=tmp_path / "images")
    assert images == []


def test_extraction_failure_does_not_raise(tmp_path: Path) -> None:
    """Unsupported/corrupt containers must not fail parsing-level flows."""
    bad = tmp_path / "bad.pdf"
    bad.write_bytes(b"not a pdf")
    images = extract_images(bad, out_dir=tmp_path / "images")
    assert images == []
