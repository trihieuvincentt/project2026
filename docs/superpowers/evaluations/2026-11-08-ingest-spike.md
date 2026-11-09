# Ingest spike — 2026-11-08 (executed 2026-11-09)

## Scope

Task 9 of the hybrid search implementation plan: validate Docling parsing
quality and tune chunk target/overlap before release.

**Status: partial — synthetic fixtures only.** No real user-provided
PDF/DOCX samples were available in the workspace at execution time. The
spike below runs the full local parse pipeline on generated PDF/DOCX
fixtures; rerun `python scripts/evaluate_parsing.py <user files>` once real
samples exist. The image-understanding gate (Step 4) is **not started** — it
requires ~10 representative user images and a human review pass.

## Synthetic-fixture spike results

Generated: `sample_vi.pdf` (2 pages: English + Vietnamese paragraphs,
Unicode via insert_htmlbox) and `sample_en.docx` (heading + paragraph).
Report: `ingest-spike-report.md`.

Findings:

1. **Vietnamese Unicode is preserved end-to-end** when the PDF has a proper
   text layer (verified by `test_pdf_yields_text_and_page_metadata` asserting
   `"Tìm kiếm lai"` survives parsing).
2. **Headings rendered via PyMuPDF htmlbox are dropped** by Docling's layout
   model on synthetic PDFs (not a text-layer issue — real PDFs are expected
   to behave differently; verify with real samples before release).
3. **DOCX headings and sections split correctly** — the heading-split logic
   in `_split_markdown_sections` produces per-heading sections (pinned by
   `test_docx_yields_text_and_section_metadata`).
4. **Page metadata is not exposed** by Docling for these synthetic PDFs
   (`page_range: n/a` in the report); sections carry `page=None`. Real PDFs
   may populate pages via Docling's page model — recheck with real samples.
5. **Chunk target/overlap**: 700 tokens / 10% overlap unchanged — synthetic
   samples are too small to exercise tuning; revisit with real syllabi.

## Known limitations (spec anti-goal check)

- PDF-native math: not exercised by synthetic fixtures; Docling converts
  OMML→LaTeX best-effort for DOCX only (Task 2 step). Real-sample check
  pending.
- Image understanding: permanently optional; gate not run. Core system is
  valid without it (spec).

## Next actions for the user

- Provide 1–2 real syllabus PDFs (one English, one Vietnamese) and rerun:
  `PYTHONPATH=. python scripts/evaluate_parsing.py <files>`
- Optionally provide ~10 representative document images for the vision gate.
