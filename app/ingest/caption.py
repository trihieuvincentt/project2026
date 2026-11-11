"""Caption extracted images with Gemini Vision; skip tiny/duplicate ones."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path

from PIL import Image

from app.core.retry import TransientError, with_retries
from app.ingest.images import ExtractedImage

CAPTION_MODEL = "gemini-3.8-flash"
MIN_IMAGE_PX = 100
MIN_IMAGE_BYTES = 5_000
MAX_IMAGES_PER_DOC = 40

_CAPTION_INSTRUCTION = (
    "Describe this figure from a document in 1-3 factual sentences: what it "
    "shows (chart type, diagram, photo), its axes/labels/annotations if any, "
    "and the key relationships or data points it communicates. Do not "
    "speculate about anything not visible. Write in {language}."
)

_MIME_BY_EXT = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png"}


@dataclass
class CaptionedImage:
    ref: str
    path: Path
    caption: str


def _eligible(img: ExtractedImage) -> bool:
    """True when the image is big enough and readable to be worth captioning.

    A predicate must never raise: any failure (missing file, corrupt data,
    PIL's DecompressionBombError on huge headers) means "skip this image".
    """
    if img.path is None:
        return False
    try:
        size = img.path.stat().st_size
        if size < MIN_IMAGE_BYTES:
            return False
        with Image.open(img.path) as opened:
            width, height = opened.size
    except Exception:  # noqa: BLE001 — any read/decode failure skips the image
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


def _mime_type(path: Path) -> str:
    return _MIME_BY_EXT.get(path.suffix.lower(), "image/png")


def _gemini_captioner():
    """Default captioner: one Gemini Vision call per image, bounded retries."""
    from google import genai
    from google.genai import types

    from app.core.config import get_settings

    client = genai.Client(api_key=get_settings().gemini_api_key)

    def caption(path: Path, language: str) -> str:
        def call() -> str:
            try:
                response = client.models.generate_content(
                    model=CAPTION_MODEL,
                    contents=[
                        types.Part.from_text(
                            text=_CAPTION_INSTRUCTION.format(language=language)
                        ),
                        types.Part.from_bytes(
                            data=path.read_bytes(), mime_type=_mime_type(path)
                        ),
                    ],
                    config=types.GenerateContentConfig(temperature=0.2),
                )
            except TimeoutError as exc:
                raise TransientError(f"caption timeout: {exc}") from exc
            except ConnectionError as exc:
                raise TransientError(f"caption connection error: {exc}") from exc
            text = (response.text or "").strip()
            if not text:
                raise ValueError("empty caption from provider")
            return text

        return with_retries(call, attempts=2, base_delay=0.5)

    return caption


def caption_images(
    images: list[ExtractedImage],
    language: str = "en",
    captioner=None,
) -> list[CaptionedImage]:
    """Caption the captionable images; a failing image is dropped, not fatal."""
    selected = select_captionable(images)
    if not selected:
        return []
    if captioner is None:
        captioner = _gemini_captioner()

    captioned: list[CaptionedImage] = []
    for img in selected:
        try:
            text = (captioner(img.path, language) or "").strip()
        except Exception:  # noqa: BLE001 — one bad image must not fail ingest
            continue
        if not text:
            continue
        captioned.append(CaptionedImage(ref=img.name, path=img.path, caption=text))
    return captioned
