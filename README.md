# project2026: Hybrid Search RAG

Local-only multilingual (English/Vietnamese) hybrid retrieval service:
ingest PDF/DOCX/TXT into Qdrant Cloud with dense Gemini embeddings plus
language-aware sparse vectors, then serve cross-language hybrid search
through a FastAPI backend and a plain vanilla web UI.

## Architecture

- **Parsing** — Docling (PDF/DOCX), direct UTF-8 (TXT); optional image
  extraction via PyMuPDF/zipfile, all local.
- **Chunking** — structure-aware (tables kept whole when they fit, code
  fences intact), ~700 tokens with ~10% overlap, deterministic UUID5
  document/chunk IDs, per-chunk language label (`en` / `vi` / `unknown`).
- **Sparse vectors** — pyvi segmentation for Vietnamese (with
  accent-stripped variants so `hoa hoc` matches `hóa học`), Unicode-aware
  tokenizer for English; identical tokenization at ingest and query time.
- **Dense vectors** — `gemini-embedding-001`, 3072 dims,
  `RETRIEVAL_DOCUMENT` at ingest / `RETRIEVAL_QUERY` at search.
- **Retrieval** — Vietnamese queries get a Gemini English translation so
  both language pools are searched; up to four prefetches (dense + sparse
  per query variant) fused by Qdrant server-side RRF.
- **Reranking** — `jina-reranker-v3.5`, top 50 candidates, language-matched
  query per candidate.
- **UI** — static HTML/CSS/JS (no framework); untrusted document text is
  rendered via DOM text APIs.

## Setup

Requirements: Python 3.11+.

```powershell
python -m pip install -e ".[dev]"
copy .env.example .env   # fill in real keys; .env is git-ignored
```

`.env` keys (all required — see `.env.example`):

| Key | Purpose |
|---|---|
| `QDRANT_URL` | Qdrant Cloud cluster URL |
| `QDRANT_API_KEY` | Qdrant Cloud API key |
| `GEMINI_API_KEY` | Google Gemini (embeddings + translation) |
| `JINA_API_KEY` | Jina reranker API key |

The Qdrant collection `hybrid_docs` is created idempotently on first ingest.

## Run

```powershell
uvicorn app.main:create_app --factory --host 127.0.0.1 --port 8000
```

The app wires real implementations by default: Qdrant client from `.env`,
hybrid search with Jina reranking, the ingest pipeline, and delete-with-image
cleanup. All provider calls use bounded retries on transient failures
(429/5xx/timeouts).

**Security boundary:** the server binds `127.0.0.1` only — no
authentication, not reachable from other machines. Do not expose it.

Then open <http://127.0.0.1:8000/> for the web UI.

## CLI ingest

```powershell
python -m app.cli ingest path\to\folder --qdrant-url $env:QDRANT_URL --qdrant-api-key $env:QDRANT_API_KEY --gemini-api-key $env:GEMINI_API_KEY --jina-api-key $env:JINA_API_KEY
```

(Option flags fall back to the corresponding `QDRANT_URL` / `QDRANT_API_KEY`
/ `GEMINI_API_KEY` / `JINA_API_KEY` environment variables.)

## HTTP API

| Method | Path | Body / Params | Response |
|---|---|---|---|
| GET | `/api/health` | — | `{status, points_count, documents_count}` |
| POST | `/api/ingest` | multipart `files` (PDF/DOCX/TXT, ≤20 MB each) | `{results: [{filename, doc_id, chunks_count, error}]}` |
| POST | `/api/search` | `{query, top_k?}` (default 10, max 50) | `{results: [{payload, rrf_score, rerank_score, snippet}]}` |
| DELETE | `/api/docs/{doc_id}` | — | `{deleted}` — removes points + generated images |

Extracted images are served under `/images/…`; the static UI under `/static/…`.

## Tests

```powershell
python -m pytest -q
```

## Quota / retry notes

- Gemini embedding batches are capped at 100 texts per call.
- Provider failures surface per file during ingest (independent failures);
  search returns HTTP 503 with the provider error when Qdrant/Gemini/Jina
  are unreachable.
- Translation failures degrade gracefully to the original query.

## Parsing spike

See `docs/superpowers/evaluations/2026-11-08-ingest-spike.md` for the
current parse-quality evaluation status (synthetic fixtures only; rerun
`PYTHONPATH=. python scripts/evaluate_parsing.py <files>` on real samples).

## Diagnostics

`scripts/check_doc_images.py` (what is indexed for a document) and
`scripts/diag_fig11.py` (replays the founding "Hình 1-1" incident) are
explained in `docs/debug-scripts.md`. Retrieval quality is measured
against the golden set — see `docs/superpowers/evaluations/2026-11-17-retrieval-baseline.md`.
Answer quality (faithfulness, citations, relevance) is measured by a
source-grounded LLM judge over the same golden set — run
`python scripts/measure_answers.py --delay 5`.
