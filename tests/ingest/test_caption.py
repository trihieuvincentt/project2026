"""Tests for image filtering, dedupe, and captioning."""
from __future__ import annotations

import random
from pathlib import Path

from PIL import Image

from app.ingest.caption import MAX_IMAGES_PER_DOC, select_captionable
from app.ingest.images import ExtractedImage


def make_png(path: Path, width: int, height: int, color=(255, 0, 0)) -> Path:
    """Noise-filled PNG so it stays above the 5 KB floor (flat fills don't)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    rng = random.Random(hash(color) & 0xFFFFFFFF)
    pixels = bytes(rng.randrange(256) for _ in range(width * height * 3))
    Image.frombytes("RGB", (width, height), pixels).save(path)
    return path


def test_small_images_are_skipped(tmp_path: Path) -> None:
    too_small = ExtractedImage("a_p0_i0.png", make_png(tmp_path / "a_p0_i0.png", 60, 60))
    tall_enough = ExtractedImage("a_p1_i0.png", make_png(tmp_path / "a_p1_i0.png", 200, 200))

    kept = select_captionable([too_small, tall_enough])

    assert [i.name for i in kept] == ["a_p1_i0.png"]


def test_tiny_byte_size_is_skipped_even_when_large_px(tmp_path: Path) -> None:
    # A flat-colour 300x300 PNG compresses far below 5 KB.
    flat_path = tmp_path / "flat.png"
    Image.new("RGB", (300, 300), (255, 0, 0)).save(flat_path)
    flat = ExtractedImage("a_p0_i0.png", flat_path)
    assert flat.path.stat().st_size < 5000

    assert select_captionable([flat]) == []


def test_identical_images_are_deduplicated(tmp_path: Path) -> None:
    first = make_png(tmp_path / "one.png", 300, 300)
    duplicate = tmp_path / "two.png"
    duplicate.write_bytes(first.read_bytes())

    kept = select_captionable(
        [ExtractedImage("a_p1_i0.png", first), ExtractedImage("a_p2_i0.png", duplicate)]
    )

    assert [i.name for i in kept] == ["a_p1_i0.png"]


def test_missing_file_is_skipped_not_raised(tmp_path: Path) -> None:
    missing = ExtractedImage("a_p3_i0.png", tmp_path / "nope.png")
    assert select_captionable([missing]) == []


def test_image_cap_is_enforced_in_input_order(tmp_path: Path) -> None:
    images = [
        ExtractedImage(f"a_p{i}_i0.png", make_png(tmp_path / f"p{i}.png", 300, 300, (i, 0, 0)))
        for i in range(MAX_IMAGES_PER_DOC + 5)
    ]

    kept = select_captionable(images)

    assert len(kept) == MAX_IMAGES_PER_DOC
    assert [i.name for i in kept] == [i.name for i in images[:MAX_IMAGES_PER_DOC]]
