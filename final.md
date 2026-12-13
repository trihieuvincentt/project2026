# Project File Guide

This guide describes the purpose of each project file. The repository
inventory below covers the 110 files tracked by Git. A short section at the
end describes notable local files that are present in the workspace but are
not tracked. Secrets, virtual environments, caches, uploaded documents, and
other generated runtime files are intentionally excluded.

## Project root

| File | Purpose |
|---|---|
| `.env.example` | Template for the Qdrant, Gemini, and Jina environment variables required to run the service. Copy to `.env` and replace the example values with local credentials. |
| `.gitignore` | Keeps secrets, Python environments and caches, build metadata, runtime image files, worktrees, and scratch workspaces out of version control. |
| `README.md` | Main project documentation: architecture, setup, run commands, CLI ingest, HTTP API, tests, and operational notes. |
| `pyproject.toml` | Python package metadata, runtime and development dependencies, setuptools configuration, and pytest defaults. |

## Application package (`app/`)

### Application entry points and HTTP API

| File | Purpose |
|---|---|
| `app/__init__.py` | Marks `app` as the Hybrid Search RAG Python package. |
| `app/main.py` | Creates the FastAPI application, wires real Qdrant/Gemini/Jina service functions, mounts the static UI and image directory, and serves the home page. |
| `app/cli.py` | Provides the command-line interface for ingesting supported documents from a folder. |
| `app/api/__init__.py` | Marks the HTTP API router package. |
| `app/api/health.py` | Implements `GET /api/health`, reporting service status and Qdrant point/document counts. |
| `app/api/ingest.py` | Implements multipart document uploads, validates file types and sizes, and invokes the ingest pipeline. |
| `app/api/search.py` | Implements `POST /api/search`, validates search input, invokes retrieval and optional answer generation, and shapes the response. |
| `app/api/docs.py` | Implements document deletion from Qdrant and cleanup of images generated for that document. |

### Core infrastructure (`app/core/`)

| File | Purpose |
|---|---|
| `app/core/__init__.py` | Marks the package containing shared configuration, identity, retry, health, and Qdrant utilities. |
| `app/core/config.py` | Loads and validates application settings from environment variables and `.env`. |
| `app/core/health.py` | Defines the health dependency used to provide collection counts to the health API. |
| `app/core/identity.py` | Creates deterministic UUID5 identifiers for documents, chunks, and image points; also parses page numbers from image references. |
| `app/core/qdrant.py` | Builds the Qdrant client, creates/configures the hybrid collection, and reads collection statistics. |
| `app/core/retry.py` | Provides bounded retry handling with exponential backoff for transient provider errors. |

### Document ingestion (`app/ingest/`)

| File | Purpose |
|---|---|
| `app/ingest/__init__.py` | Marks the package for parsing, chunking, and image ingestion functions. |
| `app/ingest/parse.py` | Reads TXT directly and parses PDF/DOCX with Docling into typed sections, metadata, and parse errors. |
| `app/ingest/chunk.py` | Splits parsed sections into structure-aware overlapping chunks while preserving tables/code and detecting language. |
| `app/ingest/sparse.py` | Tokenizes English and Vietnamese text and produces language-aware sparse vectors for retrieval. |
| `app/ingest/embed.py` | Creates Gemini document/query embeddings with batching, retries, and response validation. |
| `app/ingest/images.py` | Extracts images from PDF and DOCX files when image extraction is enabled. |
| `app/ingest/caption.py` | Filters and deduplicates extracted images, then generates captions with Gemini Vision. |
| `app/ingest/store.py` | Writes text chunks and image points to Qdrant and removes all points for a document. |
| `app/ingest/pipeline.py` | Orchestrates parsing, image extraction/captioning, chunking, embedding, and storage for files or paths. |

### Search and answer generation (`app/search/`)

| File | Purpose |
|---|---|
| `app/search/__init__.py` | Marks the package for query translation, hybrid retrieval, reranking, and answer generation. |
| `app/search/translation.py` | Translates Vietnamese queries to English when needed and gracefully handles translation failure. |
| `app/search/hybrid.py` | Runs dense and sparse searches, fuses candidates with Qdrant RRF, and returns reranked results. |
| `app/search/rerank.py` | Calls the Jina reranker with bounded retries and language-matched query text. |
| `app/search/answer.py` | Generates source-grounded answers with Gemini from retrieved snippets and, when available, relevant images. |

### Evaluation logic and word lists

| File | Purpose |
|---|---|
| `app/evaluation/__init__.py` | Marks the package for retrieval and answer-quality evaluation helpers. |
| `app/evaluation/retrieval_eval.py` | Loads golden-set cases, matches expected sources, and calculates retrieval metrics such as recall and MRR. |
| `app/evaluation/answer_eval.py` | Parses citations and judge verdicts, builds the evaluation prompt, and aggregates answer-quality scores without network calls. |
| `app/data/english_stopwords.txt` | English stopword list used by the sparse tokenizer. |
| `app/data/vietnamese_stopwords.txt` | Vietnamese stopword list used by the sparse tokenizer. |

## Data (`data/`)

| File | Purpose |
|---|---|
| `data/golden_set.jsonl` | Human-approved retrieval evaluation cases in JSON Lines format, including questions and expected/acceptable source chunks or images. |
| `data/images/.gitkeep` | Keeps the otherwise runtime-generated image directory in Git; extracted images themselves are ignored. |

## Web interface (`web/`)

| File | Purpose |
|---|---|
| `web/index.html` | Defines the ChatGPT-inspired interface structure, controls, accessibility labels, and stylesheet/script references. |
| `web/style.css` | Styles the responsive light/dark chat interface, sidebar, history, messages, sources, and composer. |
| `web/app.js` | Implements browser-side chat history, localStorage persistence, search/answer requests, document uploads, theme/sidebar controls, voice input, copy/regenerate, and stop behavior. |

## Utility scripts (`scripts/`)

| File | Purpose |
|---|---|
| `scripts/__init__.py` | Marks `scripts` as a Python package so shared project helpers can be imported. |
| `scripts/check_doc_images.py` | Inspects the indexed text/image points and generated captions for one document. |
| `scripts/diag_answer.py` | Diagnoses answer generation by calling the real Gemini-backed answer function. |
| `scripts/diag_e2e.py` | Exercises the production-style search and answer wiring end to end against configured providers. |
| `scripts/diag_fig11.py` | Replays the known “Hình 1-1” image-retrieval case and displays how results rank. |
| `scripts/diag_gemini_raw.py` | Calls Gemini directly to expose the underlying error from a raw content-generation request. |
| `scripts/diag_models.py` | Lists available Gemini models to help select a supported model. |
| `scripts/diag_table_answer.py` | Checks answer generation using the retrieved chunk containing a specific table. |
| `scripts/dump_chunks.py` | Dumps indexed Qdrant chunks to inspect the content and metadata actually stored. |
| `scripts/evaluate_parsing.py` | Runs the Docling parsing evaluation against supplied sample documents. |
| `scripts/evaluation_helpers.py` | Provides deterministic parsing-evaluation summaries and report formatting. |
| `scripts/measure_answers.py` | Runs answer generation and source-grounded LLM judging over the golden set, then writes an answer-quality report. |
| `scripts/measure_retrieval.py` | Measures retrieval ranking against the golden set and writes metrics and per-case results. |
| `scripts/propose_golden_questions.py` | Samples indexed source material and asks Gemini to propose candidate evaluation questions. |
| `scripts/show_chunk.py` | Prints the full text of a selected indexed chunk by its result index. |

## Tests (`tests/`)

Test modules use pytest and generally replace external provider calls with
fakes or mocks so behavior can be checked without modifying a live index.

### Shared and top-level tests

| File | Purpose |
|---|---|
| `tests/__init__.py` | Marks the test suite as a Python package. |
| `tests/conftest.py` | Defines shared pytest fixtures, including isolated settings and API clients. |
| `tests/test_cli.py` | Verifies the document-ingestion command-line interface and per-file reporting. |
| `tests/test_config.py` | Checks loading required settings, missing-key errors, and settings access. |
| `tests/test_health.py` | Verifies the health endpoint response schema and empty-collection behavior. |
| `tests/test_identity.py` | Checks deterministic document, chunk, and image UUIDs and image-page parsing. |
| `tests/test_main_wiring.py` | Verifies the production app factory wires translation, search, reranking, and other dependencies correctly. |
| `tests/test_web_contract.py` | Checks that static UI assets and expected API contracts are present and that untrusted UI content is handled safely. |

### API tests (`tests/api/`)

| File | Purpose |
|---|---|
| `tests/api/__init__.py` | Marks the API tests package. |
| `tests/api/test_docs.py` | Tests document deletion, invalid IDs, and safe cleanup of generated images. |
| `tests/api/test_ingest.py` | Tests uploads, supported formats, size limits, filename handling, cleanup, and ingestion hooks. |
| `tests/api/test_search.py` | Tests search request validation, response shape, provider errors, and operation without answer generation. |

### Core tests (`tests/core/`)

| File | Purpose |
|---|---|
| `tests/core/__init__.py` | Marks the core tests package. |
| `tests/core/test_qdrant.py` | Tests collection creation/configuration, indexes, client setup, and collection statistics using mocked Qdrant clients. |
| `tests/core/test_retry.py` | Tests retries for transient errors, no retry for permanent errors, attempt limits, and backoff bounds. |

### Ingestion tests (`tests/ingest/`)

| File | Purpose |
|---|---|
| `tests/ingest/__init__.py` | Marks the ingestion tests package. |
| `tests/ingest/fixtures_builders.py` | Builds synthetic PDF/DOCX files used by parser tests. |
| `tests/ingest/test_caption.py` | Tests image eligibility, duplicate filtering, caption order, size limits, and failure handling. |
| `tests/ingest/test_chunk.py` | Tests chunk IDs, token targets/overlap, table and code integrity, language labels, and image references. |
| `tests/ingest/test_embed.py` | Tests Gemini embedding task types, batching, dimensions, response validation, and retry behavior. |
| `tests/ingest/test_images.py` | Tests PDF/DOCX image extraction, disabled extraction, TXT behavior, and extraction failures. |
| `tests/ingest/test_language_detection.py` | Tests Vietnamese language detection and accented/unaccented sparse-token matching. |
| `tests/ingest/test_parse.py` | Tests TXT/PDF/DOCX parsing, page/section metadata, unsupported/missing/corrupt files, and Markdown splitting. |
| `tests/ingest/test_pipeline.py` | Tests complete ingestion orchestration, re-ingest replacement, failure safety, image indexing, and per-file results. |
| `tests/ingest/test_sparse.py` | Tests bilingual tokenization, stopword handling, accent normalization, and deterministic sparse vectors. |
| `tests/ingest/test_store.py` | Tests Qdrant point payloads/IDs, image-vector alignment, and document deletion filters. |

### Search tests (`tests/search/`)

| File | Purpose |
|---|---|
| `tests/search/__init__.py` | Marks the search tests package. |
| `tests/search/test_answer.py` | Tests Gemini answer context/citations, empty results, provider failures, and safe handling of retrieved images. |
| `tests/search/test_hybrid.py` | Tests dense/sparse prefetches, translation variants, RRF results, reranker inputs, and graceful translation failure. |
| `tests/search/test_rerank.py` | Tests Jina request construction, candidate limits, retry policy, and language-matched reranking. |
| `tests/search/test_translation.py` | Tests Vietnamese translation, language skip rules, empty/failing translation, and retry behavior. |

### Evaluation tests (`tests/evaluation/`)

| File | Purpose |
|---|---|
| `tests/evaluation/__init__.py` | Marks the evaluation tests package. |
| `tests/evaluation/test_answer_eval.py` | Tests citation parsing, judge prompts/verdicts, malformed responses, and answer-metric aggregation. |
| `tests/evaluation/test_evaluation_helpers.py` | Tests deterministic parsing statistics and Markdown report formatting. |
| `tests/evaluation/test_measure_answers.py` | Tests answer measurement, context selection, judging, error rows, pacing, and report generation. |
| `tests/evaluation/test_measure_retrieval.py` | Tests retrieval measurement, missing-source reporting, error handling, pacing, and report formatting. |
| `tests/evaluation/test_propose_questions.py` | Tests candidate-question prompt construction, sampling, failure handling, and conversion to golden cases. |
| `tests/evaluation/test_retrieval_eval.py` | Tests golden-case loading, source matching/ranking, missing-source classification, recall, and MRR. |

### Integration tests (`tests/integration/`)

| File | Purpose |
|---|---|
| `tests/integration/__init__.py` | Marks the integration tests package. |
| `tests/integration/test_local_smoke.py` | Runs a provider-stubbed ingest → search → delete → health flow and checks loopback-only server configuration. |

## Design and operational documentation (`docs/`)

| File | Purpose |
|---|---|
| `docs/debug-scripts.md` | Explains how to run and interpret the image-index and “Hình 1-1” diagnostic scripts. |
| `docs/superpowers/specs/2026-11-08-hybrid-search-design.md` | Design decisions and architecture for bilingual hybrid retrieval, ingestion, APIs, UI, and evaluation. |
| `docs/superpowers/specs/2026-11-10-image-captioning-design.md` | Design for extracting, captioning, indexing, and retrieving document images. |
| `docs/superpowers/specs/2026-11-11-golden-set-design.md` | Design for the human-reviewed retrieval golden set and its quality metrics. |
| `docs/superpowers/specs/2026-11-17-answer-eval-design.md` | Design for source-grounded LLM judging of answer faithfulness, citations, and relevance. |
| `docs/superpowers/plans/2026-11-08-hybrid-search-implementation.md` | Implementation plan for the original service, from parsing and storage through search, UI, tests, and operations. |
| `docs/superpowers/plans/2026-11-10-image-captioning.md` | Implementation plan for image extraction, captioning, Qdrant indexing, answer context, and UI rendering. |
| `docs/superpowers/plans/2026-11-11-golden-set.md` | Implementation plan for golden-case loading, source matching, question proposals, and retrieval measurement. |
| `docs/superpowers/plans/2026-11-17-answer-eval.md` | Implementation plan for answer-quality logic, measurement, reporting, and production wiring. |
| `docs/superpowers/evaluations/2026-11-08-ingest-spike.md` | Records the parsing spike scope, synthetic-fixture findings, limitations, and follow-up needs. |
| `docs/superpowers/evaluations/ingest-spike-report.md` | Example parsing-evaluation report for the sample PDF and DOCX documents. |
| `docs/superpowers/evaluations/2026-11-17-retrieval-baseline.md` | Stores the retrieval baseline and per-case results for the approved golden set. |
| `docs/superpowers/evaluations/2026-11-18-answer-baseline.md` | Stores answer-quality evaluation metrics and per-case judgments. |

## Local workspace files not tracked by Git

These files are present in the current workspace but are not part of the
tracked 110-file inventory. Their presence may vary between machines:

| File | Purpose |
|---|---|
| `data/golden_set_candidates.jsonl` | Candidate retrieval questions awaiting human review; unlike `data/golden_set.jsonl`, these are not the approved evaluation set. |
| `pdf_read.txt` | Local text output associated with document/PDF reading; not part of the tracked application source. |
| `title_page.txt` | Local title-page text artifact from document processing; not part of the tracked application source. |
| `uv.lock` | Local uv dependency-resolution lock file; currently untracked in this workspace. |

The local `.env` file is deliberately not documented by contents because it
holds credentials. `.venv`, cache/build directories, and runtime uploads or
extracted images are generated or machine-specific and are not listed as
project source files.
