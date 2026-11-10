# Image captioning + embedding — short design

Date: 2026-11-10
Status: awaiting approval

## Intent / why

Images extracted from PDFs/DOCX currently sit unused in `data/images/` —
invisible to search, the answer generator, and the UI. This feature makes
them first-class searchable content: Gemini Vision captions each image, the
caption is embedded (dense + sparse) as a Qdrant point in the existing
collection, and search results that hit an image render the image itself
inline (Option A, chosen by the user — one mixed results list ordered by
score, no separate images section).

## Goals

- At ingest: caption each extracted image (Gemini `gemini-3.8-flash`, same
  key as text), embed the caption with the existing embedder, upsert one
  point per image into `hybrid_docs`.
- Image points carry `content_type="image"`, `image_ref`, `caption`,
  `doc_id`, `filename`, `page`, `language` in payload; payload `text` =
  caption so hybrid search snippets and answer grounding work unchanged.
- Search: zero query-side changes — image points compete with text chunks
  in the same RRF fusion and rerank.
- UI: results with `payload.content_type == "image"` render
  `<img src="/images/{image_ref}">` above their caption.
- Delete: existing DELETE /api/docs/{doc_id} removes image points
  automatically (same `doc_id` payload filter) plus the files it already
  cleans.
- Answer generation becomes multimodal for retrieved images: when a search
  result with `content_type="image"` is in the top context, its file bytes
  are attached to the single Gemini call alongside the text context, so the
  model can answer questions about details visible only inside the image
  (not just in its caption). Capped at MAX_CONTEXT_IMAGES (3) per answer;
  a missing/unreadable file is skipped, never fails the answer.

## Non-goals

- No captioning in a language other than the document's (vi queries are
  translated to en at query time already).
- No vision Q&A with user-uploaded images — that is Phase 2, a separate
  design built on this one's multimodal generator.
- No re-processing of previously ingested documents — re-upload to benefit.
- No image bytes in Qdrant payloads; files stay on local disk.
- No OCR-to-text-index (captions only).

## Anti-goals (failure modes to avoid)

- Ingest must not fail because one image fails to caption (skip + continue).
- Tiny decorative images (icons, logos) must not flood the index:
  skip images < 100x100 px or < 5 KB.
- Duplicate images (same bytes) must not be captioned/stored twice:
  dedup by SHA-256 content hash per document.

## Approaches considered

1. **Caption text -> existing dense+sparse vectors, same collection** (CHOSEN).
   Reuses the whole retrieval stack unchanged; delete works for free.
2. Separate image collection + second query path — rejected: doubles the
   query and delete logic for no retrieval gain.
3. Multimodal image embeddings (CLIP-style) — rejected: adds a model
   dependency and a second vector space; caption-text approach rides the
   existing gemini-embedding-001 pipeline.

## Decided

- Caption model: `gemini-3.8-flash`, temperature 0.2, one call per image,
  with_retries(attempts=2); failure skips the image.
- Caption style: 1–3 factual sentences in the document's language,
  describing what the image shows (chart type, labels, relationships).
- Point ID: deterministic `uuid5(doc_id, "img:{image_ref}")` so re-ingest
  of the same file replaces, never duplicates.
- Page parsed from the `..._p{N}_i{M}.png` naming convention.
- Module layout: `app/ingest/caption.py` (caption + filter/dedup),
  `app/ingest/store.py` gains `upsert_image_points`, pipeline calls both
  after `extract_images`.

## Left to the builder

- Exact caption prompt wording; test fakes for the Vision call.
- UI card layout details for image results.
- Whether captioning runs inline during ingest (chosen: yes — simplest)
  vs a background queue (not needed at this scale).
