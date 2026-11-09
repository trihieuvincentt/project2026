"""Optional image extraction from PDF (PyMuPDF) and DOCX (zipfile walk)."""
from __future__ import annotations

import os
import pathlib
import zipfile
from dataclasses import dataclass

import pymupdf  # type: ignore


@dataclass
class ExtractedImage:
    name: str
    path: pathlib.Path | None


def extract_images(
    path: pathlib.Path,
    out_dir: pathlib.Path | None = None,
    enabled: bool = True,
    name_prefix: str | None = None,
) -> list[ExtractedImage]:
    """Extract images from a PDF/DOCX without failing parsing.

    - PDF: embedded raster images via PyMuPDF, saved into out_dir.
    - DOCX: word/media/* members via zipfile.
    - Generated names: {name_prefix or stem}_p{page}_i{idx}.{ext} — passing
      name_prefix=str(doc_id) lets DELETE /api/docs/{doc_id} clean up safely.
    - If disabled or nothing extractable: returns [], never raises.
    - Safe generated names: directory traversal is not possible because names
      are constructed by us from suffixes/counters.
    """
    if out_dir is None:
        out_dir = pathlib.Path("data/images")
    prefix = name_prefix or path.stem

    suffix = path.suffix.lower()
    images: list[ExtractedImage] = []

    if not enabled or suffix not in {".pdf", ".docx"}:
        return images

    try:
        out_dir.mkdir(parents=True, exist_ok=True)

        if suffix == ".pdf":
            images = _extract_pdf_images(path, out_dir, prefix)
        elif suffix == ".docx":
            images = _extract_docx_images(path, out_dir, prefix)
    except Exception:  # noqa: BLE001
        # Extraction must never fail parsing when unsupported/corrupt.
        return images

    return images


def _extract_pdf_images(path: pathlib.Path, out_dir: pathlib.Path, prefix: str) -> list[ExtractedImage]:
    images: list[ExtractedImage] = []
    doc = pymupdf.open(str(path))
    try:
        for page_index, page in enumerate(doc):
            for img_index, img in enumerate(page.get_images(full=True)):
                xref = img[0]
                pix = pymupdf.Pixmap(doc, xref)
                if pix.n > 4:  # CMYK -> convert to RGB for a safe PNG
                    pix = pymupdf.Pixmap(pymupdf.csRGB, pix)
                ext = "png"
                name = f"{prefix}_p{page_index}_i{img_index}.{ext}"
                out_path = out_dir / name
                pix.save(out_path)
                images.append(ExtractedImage(name=name, path=out_path))
    finally:
        doc.close()
    return images


def _extract_docx_images(path: pathlib.Path, out_dir: pathlib.Path, prefix: str) -> list[ExtractedImage]:
    images: list[ExtractedImage] = []
    with zipfile.ZipFile(str(path), "r") as zf:
        members = [zi for zi in zf.infolist() if zi.filename.startswith("word/media/")]
        for member_index, zi in enumerate(members):
            ext = os.path.splitext(zi.filename)[1].lstrip(".")
            if not ext:
                continue
            name = f"{prefix}_media{member_index}.{ext}"
            out_path = out_dir / name
            out_path.write_bytes(zf.read(zi))
            images.append(ExtractedImage(name=name, path=out_path))
    return images
