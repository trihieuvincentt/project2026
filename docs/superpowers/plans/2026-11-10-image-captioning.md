# Image Captioning + Embedding (Phase 1) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make images extracted from PDFs/DOCX searchable — Gemini Vision captions each image, the caption is embedded into the existing `hybrid_docs` collection as a point with `content_type="image"`, results render the image inline, and the answer generator receives the actual image bytes for retrieved images.

**Architecture:** Images join the existing single retrieval pipeline rather than getting their own collection: one image point = dense vector + sparse vector computed from its caption, same payload keys as text chunks so search, rerank, delete, and answer generation need no query-side branching. Only ingest (new caption step + new upsert) and two presentation surfaces (web card, answer context) change.

**Tech Stack:** Python 3.12, FastAPI, qdrant-client 1.20, google-genai (`gemini-3.8-flash`), Pillow (already installed) for image metadata, pytest.

**Spec:** `docs/superpowers/specs/2026-11-10-image-captioning-design.md`

## Global Constraints

- Caption model: `gemini-3.8-flash`, `temperature=0.2`, one call per image.
- Skip images smaller than 100 px in either dimension, or smaller than 5 000 bytes.
- Deduplicate images within one document by SHA-256 content hash.
- At most `MAX_IMAGES_PER_DOC = 40` captioned images per document (cost guard).
- Captioning failures never fail the ingest: skip the image, continue.
- Image files never leave local disk; Qdrant payload holds `image_ref` (a filename), never bytes.
- Image point IDs are deterministic: `uuid5(NAMESPACE_URL, f"img:{doc_id}:{image_ref}")`.
- All new provider calls wrap transient errors with `with_retries` from `app.core.retry`.
- Untrusted text reaches the DOM only via `textContent`; any `innerHTML` assignment goes through `DOMPurify.sanitize`.

## Review Focus

- **Zero-byte or corrupt image file** → caption step skips it and the ingest still succeeds with the document's text chunks.
- **Provider returns an empty caption or raises** → that image is skipped; other images and all text still index.
- **Image filename not matching `_p{N}_i{M}`** (e.g. DOCX `_media3.png`) → `page` is `None`, never a crash.
- **Re-ingesting the same document** → image point IDs are stable, so points are replaced, not duplicated.
- **`image_ref` containing path separators or `..`** → cannot escape the images directory when served or read for answer context.

---

### Task 1: Deterministic image point identity and page parsing

**Files:**
- Modify: `app/core/identity.py`
- Test: `tests/test_identity.py`

**Interfaces:**
- Consumes: nothing (uses `uuid` stdlib only).
- Produces:
  - `image_point_id(doc_id: uuid.UUID, image_ref: str) -> uuid.UUID`
  - `image_page_from_ref(image_ref: str) -> int | None` — 1-based page from `..._p{N}_i{M}.png`, `None` when the pattern is absent.

- [ ] **Step 1: Write the failing tests**

Add to `tests/test_identity.py`:

```python
def test_image_point_id_is_deterministic_and_doc_scoped() -> None:
    from app.core.identity import document_id, image_point_id

    doc_a = document_id("a.pdf")
    doc_b = document_id("b.pdf")
    first = image_point_id(doc_a, "a_p1_i0.png")
    assert first == image_point_id(doc_a, "a_p1_i0.png")  # stable across calls
    assert first != image_point_id(doc_b, "a_p1_i0.png")  # scoped by doc
    assert first != image_point_id(doc_a, "a_p1_i1.png")  # scoped by image


def test_image_page_from_ref_reads_pdf_naming_convention() -> None:
    from app.core.identity import image_page_from_ref

    assert image_page_from_ref("doc-uuid_p10_i0.png") == 11  # 0-based index -> 1-based page
    assert image_page_from_ref("doc-uuid_p0_i2.png") == 1
    assert image_page_from_ref("doc-uuid_media3.png") is None  # DOCX naming
    assert image_page_from_ref("") is None
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest tests/test_identity.py -v`
Expected: FAIL — `ImportError: cannot import name 'image_point_id'`

- [ ] **Step 3: Implement both helpers in `app/core/identity.py`**

`image_point_id` mirrors `chunk_id`'s UUID5 style with the `img:` prefix. `image_page_from_ref` uses `re.search(r"_p(\d+)_i\d+\.[A-Za-z0-9]+$", image_ref)` and returns `int(match.group(1)) + 1`, else `None`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m pytest tests/test_identity.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add app/core/identity.py tests/test_identity.py
git commit -m "feat: deterministic image point ids and page parsing"
```

---

### Task 2: Image filtering and deduplication

**Files:**
- Create: `app/ingest/caption.py`
- Test: `tests/ingest/test_caption.py`

**Interfaces:**
- Consumes: `app.ingest.images.ExtractedImage` (`name: str`, `path: pathlib.Path | None`).
- Produces:
  - `MIN_IMAGE_PX = 100`, `MIN_IMAGE_BYTES = 5_000`, `MAX_IMAGES_PER_DOC = 40`
  - `select_captionable(images: list[ExtractedImage]) -> list[ExtractedImage]` — applies the size floor, the SHA-256 dedupe, and the 40-image cap, preserving input order.
  - `@dataclass CaptionedImage: ref: str; path: Path; caption: str`

- [ ] **Step 1: Write the failing tests**

Create `tests/ingest/test_caption.py`:

```python
"""Tests for image filtering, dedupe, and captioning."""
from __future__ import annotations

from pathlib import Path

from PIL import Image

from app.ingest.caption import MAX_IMAGES_PER_DOC, select_captionable
from app.ingest.images import ExtractedImage


def make_png(path: Path, width: int, height: int, color=(255, 0, 0)) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (width, height), color).save(path)
    return path


def test_small_images_are_skipped(tmp_path: Path) -> None:
    too_small = ExtractedImage("a_p0_i0.png", make_png(tmp_path / "a_p0_i0.png", 60, 60))
    tall_enough = ExtractedImage("a_p1_i0.png", make_png(tmp_path / "a_p1_i0.png", 200, 200))

    kept = select_captionable([too_small, tall_enough])

    assert [i.name for i in kept] == ["a_p1_i0.png"]


def test_tiny_byte_size_is_skipped_even_when_large_px(tmp_path: Path) -> None:
    # A flat-colour 300x300 PNG compresses far below 5 KB.
    flat = ExtractedImage("a_p0_i0.png", make_png(tmp_path / "flat.png", 300, 300))
    flat.name = "a_p0_i0.png"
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
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest tests/ingest/test_caption.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'app.ingest.caption'`

- [ ] **Step 3: Implement `select_captionable` and the `CaptionedImage` dataclass**

`select_captionable` returns `[]` for `path is None`, skips unreadable files (`try/except OSError`), skips `st_size < MIN_IMAGE_BYTES`, opens with `PIL.Image.open` and skips when `width < MIN_IMAGE_PX or height < MIN_IMAGE_PX`, then dedupes on `hashlib.sha256(path.read_bytes()).hexdigest()` seen-set, then slices to `MAX_IMAGES_PER_DOC`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m pytest tests/ingest/test_caption.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add app/ingest/caption.py tests/ingest/test_caption.py
git commit -m "feat: filter and dedupe extracted images before captioning"
```

---

### Task 3: Gemini Vision captioning

**Files:**
- Modify: `app/ingest/caption.py`
- Test: `tests/ingest/test_caption.py`

**Interfaces:**
- Consumes: `select_captionable`, `CaptionedImage` from Task 2.
- Produces:
  - `CAPTION_MODEL = "gemini-3.8-flash"`
  - `caption_images(images: list[ExtractedImage], language: str = "en", captioner=None) -> list[CaptionedImage]` — filters via `select_captionable`, then captions each survivor; a failing/locally-empty caption drops that image from the result.

- [ ] **Step 1: Write the failing tests**

Append to `tests/ingest/test_caption.py`:

```python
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
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest tests/ingest/test_caption.py -v`
Expected: FAIL — `ImportError: cannot import name 'caption_images'`

- [ ] **Step 3: Implement `caption_images` and the default Gemini captioner**

Signature: `caption_images(images, language="en", captioner=None) -> list[CaptionedImage]`. When `captioner is None`, build `_gemini_captioner()` returning a callable `(path, language) -> str` that opens the file, calls `client.models.generate_content(model=CAPTION_MODEL, contents=[types.Part.from_text(text=<instruction>), types.Part.from_bytes(data=path.read_bytes(), mime_type="image/png")], config=types.GenerateContentConfig(temperature=0.2))`, and wraps `TimeoutError`/`ConnectionError` as `TransientError` inside `with_retries(attempts=2, base_delay=0.5)`. The instruction asks for 1–3 factual sentences describing what the figure shows (chart type, axes, labels, relationships) in `${language}`, with no speculation. Non-PNG extensions map to `image/jpeg` for `.jpg/.jpeg`, else `image/png`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m pytest tests/ingest/test_caption.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add app/ingest/caption.py tests/ingest/test_caption.py
git commit -m "feat: caption images with Gemini Vision, skipping failures"
```

---

### Task 4: Upsert image points into the hybrid collection

**Files:**
- Modify: `app/ingest/store.py`
- Test: `tests/ingest/test_store.py`

**Interfaces:**
- Consumes: `image_point_id`, `image_page_from_ref` (Task 1); `CaptionedImage` (Task 2).
- Produces:
  - `upsert_image_points(client, collection_name: str, doc_id: uuid.UUID, images: list[CaptionedImage], dense_vectors: list[list[float]], sparse_vectors: list, filename: str, language: str) -> int`
  - Payload written per point: `doc_id`, `filename`, `chunk_index=-1`, `page` (from `image_page_from_ref`), `section=None`, `content_type="image"`, `language`, `text` (= the caption), `image_refs=[]`, `image_ref`, `caption`.

- [ ] **Step 1: Write the failing tests**

Append to `tests/ingest/test_store.py`:

```python
def test_upsert_image_points_writes_image_payload() -> None:
    from app.core.identity import document_id, image_point_id
    from app.ingest.caption import CaptionedImage
    from app.ingest.store import upsert_image_points

    class FakeClient:
        def __init__(self) -> None:
            self.points = []

        def upsert(self, collection_name, points) -> None:
            self.points.extend(points)

    client = FakeClient()
    doc_id = document_id("book.pdf")
    images = [
        CaptionedImage(ref=f"{doc_id}_p4_i0.png", path=Path("x.png"), caption="Figure 5-2: RLHF loop.")
    ]

    count = upsert_image_points(
        client,
        "hybrid_docs",
        doc_id,
        images,
        dense_vectors=[[0.5] * 3072],
        sparse_vectors=[SparseVector(indices=[1], values=[0.7])],
        filename="book.pdf",
        language="en",
    )

    assert count == 1
    payload = client.points[0].payload
    assert str(client.points[0].id) == str(image_point_id(doc_id, images[0].ref))
    assert payload["content_type"] == "image"
    assert payload["image_ref"] == images[0].ref
    assert payload["caption"] == "Figure 5-2: RLHF loop."
    assert payload["text"] == payload["caption"]  # search + grounding read `text`
    assert payload["page"] == 5  # 0-based _p4 -> page 5
    assert payload["filename"] == "book.pdf"
    assert payload["language"] == "en"


def test_upsert_image_points_rejects_misaligned_vectors() -> None:
    from app.core.identity import document_id
    from app.ingest.caption import CaptionedImage
    from app.ingest.store import upsert_image_points

    class FakeClient:
        def upsert(self, collection_name, points) -> None:
            raise AssertionError("must not upsert on misaligned input")

    with pytest.raises(ValueError):
        upsert_image_points(
            FakeClient(), "hybrid_docs", document_id("a.pdf"),
            [CaptionedImage("a_p1_i0.png", Path("x.png"), "cap")],
            dense_vectors=[],
            sparse_vectors=[],
            filename="a.pdf",
            language="en",
        )
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest tests/ingest/test_store.py -v`
Expected: FAIL — `ImportError: cannot import name 'upsert_image_points'`

- [ ] **Step 3: Implement `upsert_image_points` in `app/ingest/store.py`**

Build `models.PointStruct` per image with `id=str(image_point_id(doc_id, img.ref))`, the same `vector={"": dense, SPARSE_VECTOR_NAME: sparse}` shape `upsert_chunks` uses, and the payload listed in Interfaces. Raise `ValueError("images, dense_vectors, sparse_vectors must align")` before any client call when lengths differ.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m pytest tests/ingest/test_store.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add app/ingest/store.py tests/ingest/test_store.py
git commit -m "feat: upsert image points into the hybrid collection"
```

---

### Task 5: Wire captioning into the ingest pipeline

**Files:**
- Modify: `app/ingest/pipeline.py`
- Test: `tests/ingest/test_pipeline.py`

**Interfaces:**
- Consumes: `caption_images` (Task 3), `upsert_image_points` (Task 4).
- Produces:
  - `IngestResult` gains `images_count: int = 0`.
  - `ingest_file(..., captioner=None)` — new keyword-only parameter forwarded to `caption_images`; tests inject a fake.

- [ ] **Step 1: Write the failing tests**

Append to `tests/ingest/test_pipeline.py`:

```python
def build_pdf_with_big_image(path: Path) -> Path:
    """A PDF page whose embedded image survives both size floors.

    The PNG is random noise so it compresses to well over the 5 KB floor
    (a flat-colour PNG would be filtered out by select_captionable).
    """
    import io

    import pymupdf
    from PIL import Image

    import random

    rng = random.Random(7)
    noise = Image.frombytes(
        "RGB", (200, 200), bytes(rng.randrange(256) for _ in range(200 * 200 * 3))
    )
    buf = io.BytesIO()
    noise.save(buf, format="PNG")

    doc = pymupdf.open()
    page = doc.new_page(width=600, height=600)
    page.insert_image(pymupdf.Rect(50, 50, 450, 450), stream=buf.getvalue())
    page.insert_text((72, 520), "A page with a large decorative figure")
    doc.save(path)
    doc.close()
    return path


def test_ingest_captions_images_and_upserts_image_points(tmp_path: Path) -> None:
    pdf = build_pdf_with_big_image(tmp_path / "fig.pdf")
    qdrant = FakeQdrant()
    seen: list = []

    def fake_captioner(path, language):
        seen.append(path)
        return "A large teal square figure."

    result = ingest_file(
        pdf,
        qdrant_client=qdrant,
        embedder=FakeEmbedder(),
        collection="hybrid_docs",
        images_dir=tmp_path / "images",
        captioner=fake_captioner,
    )

    assert result.error is None
    assert result.images_count == 1
    image_points = [p for p in qdrant.upserted if p.payload.get("content_type") == "image"]
    assert len(image_points) == 1
    assert image_points[0].payload["caption"] == "A large teal square figure."
    assert image_points[0].payload["text"] == "A large teal square figure."


def test_captioning_failure_still_ingests_text(tmp_path: Path) -> None:
    pdf = build_pdf_with_big_image(tmp_path / "fig2.pdf")
    qdrant = FakeQdrant()

    def broken_captioner(path, language):
        raise RuntimeError("vision down")

    result = ingest_file(
        pdf,
        qdrant_client=qdrant,
        embedder=FakeEmbedder(),
        collection="hybrid_docs",
        images_dir=tmp_path / "images",
        captioner=broken_captioner,
    )

    assert result.error is None
    assert result.chunks_count >= 1
    assert result.images_count == 0
    assert any(p.payload.get("content_type") != "image" for p in qdrant.upserted)


def test_reingest_produces_identical_image_point_ids(tmp_path: Path) -> None:
    pdf = build_pdf_with_big_image(tmp_path / "fig3.pdf")
    qdrant = FakeQdrant()
    kwargs = dict(
        qdrant_client=qdrant,
        embedder=FakeEmbedder(),
        collection="hybrid_docs",
        images_dir=tmp_path / "images",
        captioner=lambda p, l: "Stable caption.",
    )

    ingest_file(pdf, **kwargs)
    first_ids = {str(p.id) for p in qdrant.upserted if p.payload.get("content_type") == "image"}
    qdrant.upserted.clear()
    ingest_file(pdf, **kwargs)
    second_ids = {str(p.id) for p in qdrant.upserted if p.payload.get("content_type") == "image"}

    assert first_ids and first_ids == second_ids
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest tests/ingest/test_pipeline.py -v`
Expected: FAIL — `TypeError: ingest_file() got an unexpected keyword argument 'captioner'`

- [ ] **Step 3: Wire the caption stage into `ingest_file`**

Order inside the `try`: parse → `extract_images` → `parsed.images = extracted` → `chunk_document` → `doc_language = chunks[0].language if chunks else "en"` → `captioned = caption_images(extracted, doc_language, captioner=captioner)` → embed text + sparse for chunks → embed `[c.caption for c in captioned]` and `to_sparse_vector(c.caption, doc_language)` for images → `ensure_collection` → `delete_document` → `upsert_chunks` → `upsert_image_points`. Replace the `if not chunks:` early return with `if not chunks and not captioned:` returning `"no content extracted"`, so an image-only PDF still indexes its captions. Return `IngestResult(filename, str(doc_id), len(chunks), None, images_count=len(captioned))` — update the other three `IngestResult(...)` constructions to pass `images_count=0`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m pytest tests/ingest/test_pipeline.py -v`
Expected: PASS

- [ ] **Step 5: Run the whole suite for regressions**

Run: `python -m pytest -q`
Expected: PASS (existing count + new tests)

- [ ] **Step 6: Commit**

```bash
git add app/ingest/pipeline.py tests/ingest/test_pipeline.py
git commit -m "feat: caption and index images during ingest"
```

---

### Task 6: Attach retrieved image bytes to answer generation

**Files:**
- Modify: `app/search/answer.py`, `app/main.py`
- Test: `tests/search/test_answer.py`

**Interfaces:**
- Consumes: nothing new from earlier tasks (reads `payload["image_ref"]` written by Task 4).
- Produces:
  - `MAX_CONTEXT_IMAGES = 3`
  - `generate_answer(query, results, client=None, images_dir: Path | None = None) -> AnswerResult` — for each result whose `payload["content_type"] == "image"` (at most `MAX_CONTEXT_IMAGES`), read `images_dir / image_ref` and attach the bytes as a `types.Part.from_bytes(data=..., mime_type="image/png")` next to the text part.
  - `app/main.py` passes the effective images dir into the wired answer function.

- [ ] **Step 1: Write the failing tests**

Append to `tests/search/test_answer.py`:

```python
def _image_result(image_ref: str, caption: str) -> _SearchResult:
    return _SearchResult(
        payload={"filename": "book.pdf", "content_type": "image", "image_ref": image_ref, "text": caption},
        rrf_score=0.8,
        snippet=caption,
    )


def test_generate_answer_attaches_image_bytes_for_image_results(tmp_path) -> None:
    from PIL import Image

    ref = "doc_p4_i0.png"
    Image.new("RGB", (64, 64), (0, 128, 255)).save(tmp_path / ref)

    fake = FakeGemini()
    generate_answer("Hình này mô tả gì?", [_image_result(ref, "A blue square.")], client=fake, images_dir=tmp_path)

    parts = fake.last_parts
    assert any(getattr(p, "inline_data", None) is not None for p in parts), "image bytes must be attached"
    assert any(getattr(p, "text", None) and "A blue square." in p.text for p in parts)


def test_missing_image_file_is_skipped_not_fatal(tmp_path) -> None:
    fake = FakeGemini()
    answer = generate_answer(
        "Hình này mô tả gì?",
        [_image_result("absent_p1_i0.png", "Caption only.")],
        client=fake,
        images_dir=tmp_path,
    )

    assert "Caption only." in fake.calls[0]["prompt"]
    assert answer.answer == "Câu trả lời mẫu"


def test_at_most_three_images_are_attached(tmp_path) -> None:
    from PIL import Image

    refs = [f"doc_p{i}_i0.png" for i in range(5)]
    for ref in refs:
        Image.new("RGB", (64, 64), (i, 0, 0)).save(tmp_path / ref)

    fake = FakeGemini()
    generate_answer("q", [_image_result(r, f"Caption {r}") for r in refs], client=fake, images_dir=tmp_path)

    attached = [p for p in fake.last_parts if getattr(p, "inline_data", None) is not None]
    assert len(attached) == 3


def test_image_ref_cannot_escape_images_dir(tmp_path) -> None:
    """A hostile image_ref must not read outside images_dir."""
    outside = tmp_path.parent / "secret.png"
    outside.write_bytes(b"\x89PNG\r\n\x1a\nnot-really")

    fake = FakeGemini()
    generate_answer("q", [_image_result("../secret.png", "Cap.")], client=fake, images_dir=tmp_path)

    assert all(getattr(p, "inline_data", None) is None for p in fake.last_parts)
```

The `FakeGemini` stub needs `last_parts` — update `_FakeModels.generate_content` to store `self._calls.append({"model": model, "prompt": prompt, "parts": [p for c in contents for p in c.parts]})` and have `FakeGemini` expose `last_parts` reading the final call's `parts`.

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest tests/search/test_answer.py -v`
Expected: FAIL — `TypeError: generate_answer() got an unexpected keyword argument 'images_dir'`

- [ ] **Step 3: Implement image attachment and the path guard**

In `generate_answer`, resolve `base = images_dir or DEFAULT_IMAGES_DIR` (`Path("data/images")`). For each image result (cap `MAX_CONTEXT_IMAGES`), compute `candidate = (base / image_ref).resolve()` and accept only when `base.resolve() in candidate.parents`; read bytes; map `.jpg`/`.jpeg` to `image/jpeg`, else `image/png`; wrap `OSError` in `try/except` and skip. Build `parts = [types.Part.from_text(text=prompt_text)] + image_parts` and pass `parts=parts`.

- [ ] **Step 4: Wire the images dir through `app/main.py`**

Reorder `create_app` so `effective_images = images_dir or _IMAGES_DIR` is computed before the router wiring, then set `search_api._answer_fn = (lambda fn: (lambda q, r: fn(q, r, images_dir=effective_images)))(_real_answer_fn())` for the default branch; keep the injected-`answer_fn` and `answer_fn=False` branches unchanged.

- [ ] **Step 5: Run tests to verify they pass**

Run: `python -m pytest tests/search/test_answer.py tests/api/test_search.py -v`
Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add app/search/answer.py app/main.py tests/search/test_answer.py
git commit -m "feat: attach retrieved image bytes to answer generation"
```

---

### Task 7: Render images in the search results UI

**Files:**
- Modify: `web/app.js`, `web/style.css`
- Test: `tests/test_web_contract.py`

**Interfaces:**
- Consumes: `results[].payload.content_type`, `results[].payload.image_ref` from the API.
- Produces: no new API surface.

- [ ] **Step 1: Write the failing tests**

Append to `tests/test_web_contract.py`:

```python
def test_ui_renders_image_results_from_images_route() -> None:
    app_js = (WEB_DIR / "app.js").read_text(encoding="utf-8")
    assert 'content_type === "image"' in app_js or 'content_type == "image"' in app_js
    assert "/images/" in app_js


def test_ui_image_source_is_encoded_not_interpolated_raw() -> None:
    """image_ref comes from the index; it must be URL-encoded and set via a
    property assignment, never concatenated into innerHTML."""
    app_js = (WEB_DIR / "app.js").read_text(encoding="utf-8")
    assert "encodeURIComponent" in app_js
    image_html = [ln for ln in app_js.splitlines() if "img" in ln and "innerHTML" in ln]
    assert image_html == [], "image markup must be built with createElement, not innerHTML"
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest tests/test_web_contract.py -v`
Expected: FAIL — assertions on `content_type === "image"` / `encodeURIComponent`

- [ ] **Step 3: Render the image card**

In the result loop, branch on `res.payload.content_type === "image"`: create `img = document.createElement("img")`, set `img.className = "result-image"`, `img.alt = res.payload.caption || ""`, `img.src = "/images/" + encodeURIComponent(res.payload.image_ref)`; append it above the snippet block. Add `.result-image { max-width: 100%; border: 1px solid #ddd; border-radius: 6px; margin-bottom: 0.5rem; display: block; }` to `web/style.css`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m pytest tests/test_web_contract.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add web/app.js web/style.css tests/test_web_contract.py
git commit -m "feat: render image results in the search UI"
```

---

## Manual verification (after Task 7)

1. Restart the server: `uvicorn app.main:create_app --factory`.
2. Re-upload `Designing Large Language Model Applications.pdf` (existing documents were ingested before captioning existed).
3. Confirm `data/images/` gained no new files but the ingest result reports a non-zero `images_count`, and the health header's `points` grew by 12.
4. Search a phrasing that only makes sense as an image question — e.g. *"hình minh họa quy trình instruction-tuning"* — and confirm an image card appears among the results.
5. Ask about content visible only inside the figure, e.g. *"Trong hình về cặp câu Winograd, 'who was weak' hỏi về ai?"*, and confirm the answer reflects the figure rather than saying the document lacks the information.
