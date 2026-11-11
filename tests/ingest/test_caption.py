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


class FakeCaptioner:
    def __init__(self, replies: list[str] | None = None, fail: bool = False) -> None:
        self.calls: list[Path] = []
        self._replies = replies or []
        self._fail = fail

    def __call__(self, path: Path, language: str) -> str:
        self.calls.append(path)
        if self._fail:
            raise RuntimeError("vision provider down")
        return self._replies.pop(0) if self._replies else "A diagram showing an encoder and a decoder."


def test_caption_images_returns_captions_in_input_order(tmp_path: Path) -> None:
    from app.ingest.caption import caption_images

    images = [
        ExtractedImage("a_p1_i0.png", make_png(tmp_path / "p1.png", 300, 300, (10, 0, 0))),
        ExtractedImage("a_p2_i0.png", make_png(tmp_path / "p2.png", 300, 300, (20, 0, 0))),
    ]
    fake = FakeCaptioner(replies=["First figure.", "Second figure."])

    result = caption_images(images, language="en", captioner=fake)

    assert [c.ref for c in result] == ["a_p1_i0.png", "a_p2_i0.png"]
    assert [c.caption for c in result] == ["First figure.", "Second figure."]
    assert len(fake.calls) == 2


def test_captioning_failure_skips_only_that_image(tmp_path: Path) -> None:
    from app.ingest.caption import caption_images

    images = [
        ExtractedImage("a_p1_i0.png", make_png(tmp_path / "p1.png", 300, 300, (10, 0, 0))),
        ExtractedImage("a_p2_i0.png", make_png(tmp_path / "p2.png", 300, 300, (20, 0, 0))),
    ]

    calls = {"n": 0}

    def flaky(path, language):
        calls["n"] += 1
        if calls["n"] == 1:
            raise RuntimeError("vision provider down")
        return "Survived."

    result = caption_images(images, language="en", captioner=flaky)

    assert [c.ref for c in result] == ["a_p2_i0.png"]
    assert result[0].caption == "Survived."


def test_empty_caption_text_is_skipped(tmp_path: Path) -> None:
    from app.ingest.caption import caption_images

    images = [ExtractedImage("a_p1_i0.png", make_png(tmp_path / "p1.png", 300, 300))]

    result = caption_images(images, language="en", captioner=lambda p, l: "   ")

    assert result == []


def test_caption_images_with_no_captionable_input_makes_no_provider_call() -> None:
    from app.ingest.caption import caption_images

    fake = FakeCaptioner()
    assert caption_images([], language="en", captioner=fake) == []
    assert fake.calls == []


def test_oversized_image_is_skipped_not_raised(tmp_path: Path) -> None:
    """A PNG header declaring more pixels than PIL's bomb limit must be
    skipped, not raise: one huge image must never fail the whole ingest."""
    import struct
    import zlib

    def chunk(tag: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data))
            + tag
            + data
            + struct.pack(">I", zlib.crc32(tag + data))
        )

    width, height = 9_000, 20_000  # 180M pixels > PIL's 178,956,970 limit
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    oversized = tmp_path / "huge.png"
    # Pad with junk IDAT so the file clears the 5 KB byte floor and the
    # bomb check inside Image.open is actually reached.
    oversized.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(b"\x00") + b"junk" * 2000)
        + chunk(b"IEND", b"")
    )
    assert oversized.stat().st_size >= 5000

    assert select_captionable([ExtractedImage("a_p1_i0.png", oversized)]) == []


def test_corrupt_image_file_is_skipped_not_raised(tmp_path: Path) -> None:
    """Bytes that are not a decodable image must be skipped, not raise."""
    corrupt = tmp_path / "corrupt.png"
    corrupt.write_bytes(b"\x89PNG\r\n\x1a\n" + b"garbage" * 5000)

    assert select_captionable([ExtractedImage("a_p2_i0.png", corrupt)]) == []
