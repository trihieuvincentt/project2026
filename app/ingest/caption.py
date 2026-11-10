"""Caption extracted images with Gemini Vision; skip tiny/duplicate ones."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path

from PIL import Image

from app.ingest.images import ExtractedImage

MIN_IMAGE_PX = 100
MIN_IMAGE_BYTES = 5_000
MAX_IMAGES_PER_DOC = 40


@dataclass
class CaptionedImage:
    ref: str
    path: Path
    caption: str


def _eligible(img: ExtractedImage) -> bool:
    """True when the image is big enough and readable to be worth captioning."""
    if img.path is None:
        return False
    try:
        size = img.path.stat().st_size
        if size < MIN_IMAGE_BYTES:
            return False
        with Image.open(img.path) as opened:
            width, height = opened.size
    except OSError:
        return False
    return width >= MIN_IMAGE_PX and height >= MIN_IMAGE_PX


def select_captionable(images: list[ExtractedImage]) -> list[ExtractedImage]:
    """Drop too-small, unreadable, and duplicate images; cap per document.

    Duplicates are found by SHA-256 of the file bytes; the first occurrence
    wins and input order is preserved.
    """
    kept: list[ExtractedImage] = []
    seen_hashes: set[str] = set()
    for img in images:
        if len(kept) >= MAX_IMAGES_PER_DOC:
            break
        if not _eligible(img):
            continue
        try:
            digest = hashlib.sha256(img.path.read_bytes()).hexdigest()
        except OSError:
            continue
        if digest in seen_hashes:
            continue
        seen_hashes.add(digest)
        kept.append(img)
    return kept
