# Golden set + retrieval measurement — short design

Date: 2026-11-11
Status: awaiting approval

## Intent / why

Every retrieval change so far was judged by feel (the top_k=3 / Hình 1-1
incident was found by luck, not measurement). This feature adds a curated
golden set of question → correct-source pairs and a measurement script that
runs the real production pipeline (translate → hybrid → rerank) and reports
recall@3, recall@5, and MRR. Every future change (caption prompt, chunking,
rerank tuning, Phase 2 vision Q&A) gets a before/after number.

## Goals

- `data/golden_set.jsonl`: 15–20 curated cases, human-approved. Mix of
  Vietnamese and English questions; at least 2 cases whose expected source
  is an image point (so image retrieval is measured, not just text).
- Candidate generation: a script proposes ~30 questions from the live index
  (Gemini reads chunk/image captions and writes a question per source);
  output goes to `data/golden_set_candidates.jsonl` for human review.
- Measurement: `scripts/measure_retrieval.py` runs the production search
  wiring over every golden case and prints a per-case table plus aggregate
  recall@3, recall@5, MRR; writes a dated report to
  `docs/superpowers/evaluations/`.
- Curation rules documented so the user can re-run the cycle alone.

## Non-goals

- No answer-quality scoring (citation faithfulness, hallucination) — the
  golden set measures retrieval; answer evaluation is a separate design.
- No automated threshold gate in CI — this is a report, not a test gate.
- No changes to the search path itself.

## Anti-goals (failure modes to avoid)

- Golden cases must not be generated-and-trusted by Gemini alone: every
  case in `golden_set.jsonl` is human-approved. AI proposes; the user keeps,
  edits, or deletes.
- A golden case must never reference a chunk by UUID alone — references use
  (filename, chunk_index) for text and (filename, image_ref) for images so
  re-ingest of unchanged documents keeps cases valid.
- The measurement must use the exact production wiring (translate_fn,
  rerank_fn, same defaults as `create_app`) — measuring a stripped search
  would flatter the system.

## Approaches considered

1. **JSONL golden set + measurement script in-repo** (CHOSEN). Versioned
   with the code, diffable, trivially re-runnable.
2. Spreadsheet (Google Sheets) — rejected: not diffable, no test loader,
   drifts from the repo.
3. In-test fixtures only (pytest golden cases) — rejected: measurement is a
   manual evaluation tool, not a unit test; running it needs real providers
   (Gemini/Qdrant/Jina), which unit tests must not call.

## Decided

- Golden case format (one JSON object per line):
  ```json
  {
    "id": "g01",
    "question": "Table 5-1 liệt kê những nhà cung cấp LLM nào?",
    "language": "vi",
    "kind": "text",
    "expected": [{"filename": "book.pdf", "chunk_index": 2}],
    "acceptable": [],
    "notes": "table chunk; en doc, vi question exercises translation"
  }
  ```
  `kind` is "text" or "image"; for "image" cases `expected` holds
  `{"filename": ..., "image_ref": ...}` instead of chunk_index.
- Scoring: a case's expected-or-acceptable set counts as hit if any
  referenced source appears in the top-k. MRR uses the best rank among
  expected+acceptable. k = 3 and 5 (matching the UI's typical range).
- Metrics module lives in `app/evaluation/retrieval_eval.py` (pure logic,
  unit-tested); the script only wires real providers and formats output.
- Baseline target to discuss after the first report (working goal:
  recall@5 ≥ 0.8); no gate enforced.

## Left to the builder

- Exact Gemini prompt for question proposal; sampling strategy for which
  chunks get questions (spread across documents, prefer table/image-bearing
  chunks).
- Report formatting details.

## Human's role in the loop

1. Run `scripts/propose_golden_questions.py` (writes candidates).
2. Review `data/golden_set_candidates.jsonl`: keep/edit/delete — target
   15–20 cases with at least 2 image cases.
3. Save the kept lines as `data/golden_set.jsonl`.
4. Run `scripts/measure_retrieval.py`; read the report together.
