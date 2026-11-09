# Hybrid Search RAG Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use `superpowers:subagent-driven-development` (recommended) or `superpowers:executing-plans` to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a local-only multilingual retrieval service that ingests English and Vietnamese PDF/DOCX/TXT into Qdrant Cloud and serves cross-language hybrid search results through an API and plain web UI.

**Architecture:** FastAPI separates configuration, parsing/chunking/embedding, Qdrant storage, hybrid retrieval, reranking, and HTTP routes. Ingest creates deterministic chunk IDs and stores dense Gemini vectors plus language-aware sparse vectors (Vietnamese segmentation and English tokenization); each chunk records its detected language. Search keeps the original query and, for Vietnamese queries, adds a Gemini English translation so both Vietnamese and English content can be retrieved, merges candidates through Qdrant server-side RRF, then reranks with a language-matched query. A static HTML/CSS/JS client calls the API.

**Tech Stack:** Python 3.11+, FastAPI, Pydantic Settings, Docling, PyMuPDF, qdrant-client, Google GenAI (`gemini-embedding-001`), pyvi, Jina Reranker (`jina-reranker-v3.5`), pytest, vanilla HTML/CSS/JS, marked, KaTeX.

**Spec:** `docs/superpowers/specs/2026-11-08-hybrid-search-design.md`

## Global Constraints

- Python 3.11+.
- Use Qdrant Cloud via URL + API key; do not use Docker.
- Dense model `gemini-embedding-001`, dimension 3072; query task types are `RETRIEVAL_DOCUMENT` and `RETRIEVAL_QUERY` respectively.
- Ingest PDF/DOCX/TXT in English or Vietnamese; store a detected `language` value (`en`, `vi`, or `unknown`) on each chunk. Never drop a chunk solely because language detection is uncertain.
- Sparse search uses the Vietnamese tokenizer for Vietnamese text and a Unicode-aware English tokenizer for English text; both normalize consistently between ingest and query.
- For Vietnamese queries, use Gemini to produce an English translation in addition to the original query; search both variants so Vietnamese and English documents remain discoverable. Do not translate English queries unnecessarily.
- Reranker model `jina-reranker-v3.5`; verify the provider's model ID during setup and keep it configurable.
- Read `QDRANT_URL`, `QDRANT_API_KEY`, `GEMINI_API_KEY`, and `JINA_API_KEY` from `.env`; commit `.env.example`, never secrets.
- User documents are sent only to Qdrant, Gemini, and Jina; parsing and image extraction run locally.
- Do not OCR as part of core ingest. Image understanding is an optional one-time quality gate in Task 9.
- Serve on `127.0.0.1` only; no authentication or multi-tenant behavior.
- Web UI uses plain HTML/CSS/JS, no framework.
- Re-ingest is idempotent; same filename replaces prior document; chunk IDs are deterministic.
- Keep tables intact when they fit a chunk; preserve markdown, code, and native math best-effort.

## Review Focus

- Empty, malformed, encrypted, or unsupported files must return a clear per-file error without corrupting already-ingested documents; pin with parser/upload tests in Tasks 2 and 7.
- Same filename replacement and interrupted ingest must not leave stale/duplicate chunks; pin with storage/ingest tests in Tasks 3 and 6.
- Vietnamese query with missing diacritics must share sparse terms with the accented form, and a Vietnamese query must be able to retrieve English chunks through its translated variant; pin with tests in Tasks 4 and 7.
- English identifiers, plurals, punctuation, and code-like terms must remain searchable without Vietnamese word segmentation; pin in Task 4.
- Translation failure or an ambiguous language detection result must degrade to searching the original query, not fail the entire request; pin in Task 7.
- Missing API keys, provider errors, rate limits, and timeouts must fail clearly and retry only transient failures; pin in Tasks 1, 5, and 7.
- Untrusted document text and filenames must not become executable HTML or path traversal; pin with UI escaping and image-path tests in Tasks 7 and 8.

---

### Task 1: Project scaffold, settings, and health endpoint

**Files:**
- Create: `pyproject.toml`
- Create: `.env.example`, `.gitignore`
- Create: `app/__init__.py`, `app/core/__init__.py`, `app/core/config.py`
- Create: `app/main.py`, `app/api/__init__.py`, `app/api/health.py`
- Test: `tests/conftest.py`, `tests/test_config.py`, `tests/test_health.py`

**Interfaces:**
- Produces: `Settings` with `qdrant_url`, `qdrant_api_key`, `gemini_api_key`, `jina_api_key`; `get_settings() -> Settings`; `create_app() -> FastAPI`; `GET /api/health` returns `{status, points_count, documents_count}`.

- [ ] **Step 1: Add failing settings and health tests** — verify required keys load from environment, missing keys produce a clear validation error, and the health endpoint returns a stable schema using a stubbed Qdrant service.
- [ ] **Step 2: Run tests and confirm failure** — `pytest tests/test_config.py tests/test_health.py -q` should fail because the app/interfaces are not implemented.
- [ ] **Step 3: Implement settings and app factory** — pin dependencies in `pyproject.toml`; keep `.env` ignored; expose app factory and health router; health counts must be obtained from a dependency that tests can replace.
- [ ] **Step 4: Run tests** — `pytest tests/test_config.py tests/test_health.py -q`; expect PASS.
- [ ] **Step 5: Commit** — `feat: scaffold retrieval service and health endpoint`.

### Task 2: Parse TXT, PDF, and DOCX locally

**Files:**
- Create: `app/ingest/__init__.py`, `app/ingest/parse.py`, `app/ingest/images.py`
- Test: `tests/ingest/test_parse.py`, `tests/ingest/test_images.py`, `tests/fixtures/` (small synthetic fixtures)

**Interfaces:**
- Produces: `ParsedDocument(filename: str, sections: list[ParsedSection], images: list[ExtractedImage])`; `parse_document(path: Path) -> ParsedDocument`; sections carry `text`, optional `page`, optional `section`, and `content_type`.
- Consumes: local file path only; no network/provider calls.

- [ ] **Step 1: Write parser tests** — TXT preserves Unicode; PDF/DOCX fixture yields text, page/section metadata where available, and table/code markdown; unsupported/corrupt input raises a typed `DocumentParseError`.
- [ ] **Step 2: Run tests to verify failure** — `pytest tests/ingest/test_parse.py -q`.
- [ ] **Step 3: Implement format dispatch** — TXT direct read; PDF/DOCX through Docling; DOCX OMML conversion best-effort to LaTeX; return normalized sections and actionable parse errors.
- [ ] **Step 4: Test image extraction** — PDF images via PyMuPDF and DOCX images via Docling; image extraction may be disabled and must not fail parsing when unsupported; write safe generated names under `data/images/`.
- [ ] **Step 5: Run tests** — `pytest tests/ingest/test_parse.py tests/ingest/test_images.py -q`; expect PASS.
- [ ] **Step 6: Commit** — `feat: parse documents and extract optional images`.

### Task 3: Structure-aware chunking and deterministic document identity

**Files:**
- Create: `app/ingest/chunk.py`, `app/core/identity.py`
- Test: `tests/ingest/test_chunk.py`, `tests/test_identity.py`

**Interfaces:**
- Produces: `Chunk(doc_id: str, chunk_index: int, text: str, page: int | None, section: str | None, content_type: str, language: str, image_refs: list[str])`; `chunk_document(parsed: ParsedDocument, filename: str, target_tokens: int = 700, overlap_ratio: float = 0.10) -> list[Chunk]`.
- Produces: `document_id(filename: str) -> UUID`, `chunk_id(doc_id: UUID, chunk_index: int) -> UUID`.

- [ ] **Step 1: Add tests** — assert deterministic IDs; normal text chunks target ~700 tokens with ~10% overlap; tables remain whole when they fit; oversized tables are split only at row boundaries; code fences and math text remain intact where possible; image references attach to the nearest preceding/following chunk by document order; English and Vietnamese chunks receive `en`/`vi`, while uncertain text is labeled `unknown` and retained.
- [ ] **Step 2: Run tests to verify failure** — `pytest tests/ingest/test_chunk.py tests/test_identity.py -q`.
- [ ] **Step 3: Implement identity and chunking** — derive stable UUID5 IDs from normalized filename and `(doc_id, chunk_index)`; label each chunk `en`, `vi`, or `unknown` using a lightweight detector, without discarding uncertain content; use a tokenizer/counting method documented in code and tune target after the real-document spike.
- [ ] **Step 4: Run tests** — expect PASS.
- [ ] **Step 5: Commit** — `feat: add deterministic structure-aware chunking`.

### Task 4: English and Vietnamese sparse-vector tokenizers

**Files:**
- Create: `app/ingest/sparse.py`
- Create: `app/data/vietnamese_stopwords.txt`, `app/data/english_stopwords.txt`
- Test: `tests/ingest/test_sparse.py`

**Interfaces:**
- Produces: `tokenize_vi(text: str) -> list[str]`; `tokenize_en(text: str) -> list[str]`; `to_sparse_vector(text: str, language: str) -> SparseVector` using Qdrant client type.
- `language` is `en`, `vi`, or `unknown`; unknown-language input uses the English Unicode-aware tokenizer without dropping tokens.
- Ingest and query use the same tokenization and term-ID mapping implementation.

- [ ] **Step 1: Add failing tests** — pyvi segmentation keeps Vietnamese compounds such as `tìm_kiếm`; English tokenizer lowercases and splits Unicode words while preserving identifiers such as `API-v2` predictably; stopword removal is language-specific; Vietnamese tokens include accent-stripped variants so `hoa hoc` and `hóa học` share sparse token IDs; English tokenization does not require Vietnamese segmentation; empty/punctuation-only input returns an empty sparse vector.
- [ ] **Step 2: Run tests to verify failure** — `pytest tests/ingest/test_sparse.py -q`.
- [ ] **Step 3: Implement tokenizers and vectorization** — select tokenizer by chunk/query language; load curated stopword lists; normalize tokens; namespace language-specific term IDs to avoid collisions; map terms consistently to stable positive integer IDs (collision-safe mapping); provide sorted unique indices and aligned weights.
- [ ] **Step 4: Run tests** — expect PASS.
- [ ] **Step 5: Commit** — `feat: add English and Vietnamese sparse tokenizers`.

### Task 5: Qdrant collection and storage operations

**Files:**
- Create: `app/core/qdrant.py`, `app/ingest/store.py`
- Test: `tests/core/test_qdrant.py`, `tests/ingest/test_store.py`

**Interfaces:**
- Produces: `get_qdrant_client(settings) -> QdrantClient`; `ensure_collection(client, name="hybrid_docs") -> None`; `upsert_chunks(client, chunks, dense_vectors, sparse_vectors) -> int`; `delete_document(client, doc_id) -> None`; `get_collection_stats(client) -> tuple[int, int]`.

- [ ] **Step 1: Add mocked-client tests** — collection has dense size 3072/COSINE and sparse IDF modifier; payload fields match spec including `language`; upsert uses deterministic point IDs; delete filters by `doc_id`; stats return point and distinct-document counts.
- [ ] **Step 2: Run tests to verify failure** — `pytest tests/core/test_qdrant.py tests/ingest/test_store.py -q`.
- [ ] **Step 3: Implement Qdrant client and storage** — use current qdrant-client Query API-compatible models; ensure collection idempotently; payload contains `doc_id`, `filename`, `page`, `section`, `chunk_index`, `content_type`, `language`, `text`, `image_refs`.
- [ ] **Step 4: Run tests** — expect PASS.
- [ ] **Step 5: Commit** — `feat: persist hybrid chunks in Qdrant`.

### Task 6: Gemini embedding and end-to-end ingest orchestration

**Files:**
- Create: `app/ingest/embed.py`, `app/ingest/pipeline.py`
- Create: `app/cli.py`
- Test: `tests/ingest/test_embed.py`, `tests/ingest/test_pipeline.py`, `tests/test_cli.py`

**Interfaces:**
- Produces: `embed_documents(texts: list[str]) -> list[list[float]]`; `ingest_file(path: Path) -> IngestResult`; `ingest_paths(paths: list[Path]) -> list[IngestResult]`; `IngestResult(filename: str, doc_id: str, chunks_count: int, error: str | None)`.
- Consumes: parser, chunker, sparse vectorizer, Qdrant storage, configured Gemini API.

- [ ] **Step 1: Add tests with fake Gemini/Qdrant** — document task type is `RETRIEVAL_DOCUMENT`; vectors have 3072 dimensions; batches are capped around 100; English and Vietnamese chunks use matching sparse tokenizers and persist `language`; transient rate-limit errors retry with bounded exponential backoff; permanent errors surface; same-name re-ingest removes old points and image files and leaves one current document; failure before successful replacement does not delete the old document.
- [ ] **Step 2: Run tests to verify failure** — `pytest tests/ingest/test_embed.py tests/ingest/test_pipeline.py tests/test_cli.py -q`.
- [ ] **Step 3: Implement embedding and orchestration** — inject provider clients for tests; validate response count/dimensions; stage replacement chunks before deleting old data, then replace safely; make per-file batch failures independent; CLI supports `ingest <folder>` and reports successes/errors.
- [ ] **Step 4: Run tests** — expect PASS.
- [ ] **Step 5: Commit** — `feat: ingest files into hybrid collection`.

### Task 7: Query translation, hybrid retrieval, Jina reranking, and search API

**Files:**
- Create: `app/search/__init__.py`, `app/search/translation.py`, `app/search/hybrid.py`, `app/search/rerank.py`
- Create: `app/api/search.py`, `app/api/docs.py`
- Test: `tests/search/test_translation.py`, `tests/search/test_hybrid.py`, `tests/search/test_rerank.py`, `tests/api/test_search.py`, `tests/api/test_docs.py`

**Interfaces:**
- Produces: `translate_query_to_english(query: str, language: str) -> str | None`; return `None` for English or unknown-language queries, or if optional translation fails.
- Produces: `search(query: str, top_k: int = 10) -> list[SearchResult]`; `SearchResult` includes payload, `rrf_score`, `rerank_score`, and snippet; reranker accepts the query variant matching each candidate's `language`.
- HTTP: `POST /api/search` accepts `{query, top_k?}`; `DELETE /api/docs/{doc_id}` removes Qdrant points and associated safe image files.

- [ ] **Step 1: Add translation tests with a stub Gemini client** — Vietnamese query calls the translator and returns an English translation; English query skips translation; translation errors/timeouts return `None` and preserve the original query; never translate document contents in this step.
- [ ] **Step 2: Run translation tests to verify failure** — `pytest tests/search/test_translation.py -q`.
- [ ] **Step 3: Implement query translation** — use Gemini with a translation-only prompt, no answer generation; only translate when query language is Vietnamese; bound timeout/retries and validate non-empty translation. For ambiguous or unknown query language, use original query only.
- [ ] **Step 4: Add retrieval tests** — original query searches Vietnamese chunks, translated English query searches English chunks; each query variant produces dense + language-aware sparse prefetches, fused by Qdrant server-side RRF in a single Query API call; translation failure degrades to original-query retrieval; reranker uses original Vietnamese query for Vietnamese candidates and translated English query for English candidates; rerank at most 50 candidates and return requested top-k (default 10); empty sparse vectors still permit dense search.
- [ ] **Step 5: Run tests to verify failure** — `pytest tests/search/test_hybrid.py tests/search/test_rerank.py tests/api/test_search.py tests/api/test_docs.py -q`.
- [ ] **Step 6: Implement retrieval and rerank** — embed query variants with `RETRIEVAL_QUERY`; route sparse vectors through matching tokenizer; submit up to four prefetches (dense+sparse per query variant) with server-side RRF; retain payload language and scores; apply bounded timeout/retries; validate `top_k` and return typed HTTP errors.
- [ ] **Step 7: Add docs delete endpoint** — validate UUID and ensure image deletion is constrained to generated files inside `data/images/`.
- [ ] **Step 8: Run tests** — `pytest tests/search tests/api/test_search.py tests/api/test_docs.py -q`; expect PASS.
- [ ] **Step 9: Commit** — `feat: add translated multilingual hybrid search`.

### Task 8: Upload API and plain web UI

**Files:**
- Create: `app/api/ingest.py`
- Create: `web/index.html`, `web/style.css`, `web/app.js`
- Modify: `app/main.py`
- Test: `tests/api/test_ingest.py`, `tests/test_web_contract.py`

**Interfaces:**
- HTTP: `POST /api/ingest` multipart upload of one or more PDF/DOCX/TXT files; returns per-file result and chunk counts; static root serves `web/`; `/images/...` serves extracted images.
- UI calls health, ingest, search, and delete APIs using same-origin `fetch`.

- [ ] **Step 1: Add tests** — upload accepts supported files; rejects unsupported extensions and oversized uploads with clear errors; filenames are sanitized; API returns per-file results; web static routes exist; UI renders snippets and metadata as escaped text, tables through marked, math through KaTeX, and image references only from safe local image paths.
- [ ] **Step 2: Run tests to verify failure** — `pytest tests/api/test_ingest.py tests/test_web_contract.py -q`.
- [ ] **Step 3: Implement upload handling** — enforce a configurable size limit; save uploads to generated temporary names; clean temporary files after ingest; avoid user-supplied path components.
- [ ] **Step 4: Implement vanilla UI** — include search, top-k default 10, ingest progress/errors, result score/source/snippet display, markdown table rendering and KaTeX rendering; use DOM text APIs for untrusted text and sanitize any rendered markdown/LaTeX HTML.
- [ ] **Step 5: Run tests** — `pytest -q`; expect PASS.
- [ ] **Step 6: Commit** — `feat: add upload API and retrieval web UI`.

### Task 9: Real-document parsing spike and image-understanding gate

**Files:**
- Create: `scripts/evaluate_parsing.py`, `scripts/evaluate_images.py` (only needed if images are present), `docs/superpowers/evaluations/2026-11-08-ingest-spike.md`
- Test: `tests/evaluation/test_evaluation_helpers.py`

**Interfaces:**
- Evaluation scripts operate on user-provided sample paths and emit local markdown/JSON reports; do not upload samples outside services already authorized in the spec.
- Image-understanding evaluation is optional; core system remains valid if skipped or failed.

- [ ] **Step 1: Build parse evaluation helper tests** — report extracted text, page/section boundaries, table integrity, code blocks, math text and image counts deterministically.
- [ ] **Step 2: Run helper tests to verify failure** — `pytest tests/evaluation/test_evaluation_helpers.py -q`.
- [ ] **Step 3: Run Docling spike on 1–2 user-provided PDFs** — inspect English and Vietnamese samples where available, generated markdown, language labels, page/section boundaries, table/code/math extraction, and image associations; record failures and tune chunk target/overlap; if tables or math violate anti-goals, adjust parser/chunker before proceeding to release.
- [ ] **Step 4: Optional image gate** — if user provides ~10 representative images, test Gemini Vision caption/text extraction; human reviews each once for correct image type, labels, and key values. Enable automated image descriptions only if score is at least 8/10; otherwise permanently omit OCR/vision and retain original image display only. Gate failure does not block release.
- [ ] **Step 5: Record outcomes and run full local test suite** — `pytest -q`; document the sample coverage, known PDF-native math limitations, and gate result. Never commit user documents, `.env`, or extracted personal data.
- [ ] **Step 6: Commit** — `docs: record parsing spike and evaluation results`.

### Task 10: End-to-end smoke test and operating documentation

**Files:**
- Create: `README.md`
- Create: `tests/integration/test_local_smoke.py`

- [ ] **Step 1: Add smoke test** — with provider/Qdrant clients stubbed, start FastAPI, ingest a synthetic TXT document, search it, delete it, and verify health counts; test that the server configuration binds to `127.0.0.1`.
- [ ] **Step 2: Run smoke test to verify failure** — `pytest tests/integration/test_local_smoke.py -q`.
- [ ] **Step 3: Implement README and smoke wiring** — document Python setup, `.env` keys, Qdrant collection, run command, CLI examples, upload/search/delete usage, API payloads, quota/retry notes, and no-auth local-only security boundary.
- [ ] **Step 4: Run complete validation** — `pytest -q`; expect PASS. Run `python -m compileall app` and verify no secrets are tracked.
- [ ] **Step 5: Commit** — `docs: document local setup and smoke-test retrieval flow`.
