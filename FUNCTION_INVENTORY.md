# Function and File Inventory

Generated from `D:\helloworld4`.

The scope includes tracked-style project source and documentation; hidden worktrees, virtual environments, caches, and build metadata are excluded.

## Summary

- Markdown files: 16
- Python files: 86
- Python functions: 462
- Python classes: 60
- JavaScript/TypeScript files: 1
- JavaScript/TypeScript functions: 31

## Markdown Files

### [.superpowers/sdd/hybrid-search-plan/progress.md](.superpowers/sdd/hybrid-search-plan/progress.md)
- SDD ledger — plan: docs/superpowers/plans/2026-11-08-hybrid-search-implementation.md

### [docs/debug-scripts.md](docs/debug-scripts.md)
- Script chẩn đoán (Diagnostic Scripts)
  - `check_doc_images.py` — kiểm tra ảnh đã index của một tài liệu
  - `diag_fig11.py` — tái hiện sự cố "Hình 1-1" (kỷ yếu)
  - Xem thêm

### [docs/superpowers/evaluations/2026-11-08-ingest-spike.md](docs/superpowers/evaluations/2026-11-08-ingest-spike.md)
- Ingest spike — 2026-11-08 (executed 2026-11-09)
  - Scope
  - Synthetic-fixture spike results
  - Known limitations (spec anti-goal check)
  - Next actions for the user

### [docs/superpowers/evaluations/2026-11-17-retrieval-baseline.md](docs/superpowers/evaluations/2026-11-17-retrieval-baseline.md)
- Retrieval baseline
  - Aggregate
  - Per case

### [docs/superpowers/evaluations/2026-11-18-answer-baseline.md](docs/superpowers/evaluations/2026-11-18-answer-baseline.md)
- Answer baseline
  - Aggregate
  - Per case

### [docs/superpowers/evaluations/ingest-spike-report.md](docs/superpowers/evaluations/ingest-spike-report.md)
- Ingest spike report
- Parse evaluation: sample_vi.pdf
- Parse evaluation: sample_en.docx

### [docs/superpowers/plans/2026-11-08-hybrid-search-implementation.md](docs/superpowers/plans/2026-11-08-hybrid-search-implementation.md)
- Hybrid Search RAG Implementation Plan
  - Global Constraints
  - Review Focus
    - Task 1: Project scaffold, settings, and health endpoint
    - Task 2: Parse TXT, PDF, and DOCX locally
    - Task 3: Structure-aware chunking and deterministic document identity
    - Task 4: English and Vietnamese sparse-vector tokenizers
    - Task 5: Qdrant collection and storage operations
    - Task 6: Gemini embedding and end-to-end ingest orchestration
    - Task 7: Query translation, hybrid retrieval, Jina reranking, and search API
    - Task 8: Upload API and plain web UI
    - Task 9: Real-document parsing spike and image-understanding gate
    - Task 10: End-to-end smoke test and operating documentation

### [docs/superpowers/plans/2026-11-10-image-captioning.md](docs/superpowers/plans/2026-11-10-image-captioning.md)
- Image Captioning + Embedding (Phase 1) Implementation Plan
  - Global Constraints
  - Review Focus
    - Task 1: Deterministic image point identity and page parsing
    - Task 2: Image filtering and deduplication
    - Task 3: Gemini Vision captioning
    - Task 4: Upsert image points into the hybrid collection
    - Task 5: Wire captioning into the ingest pipeline
    - Task 6: Attach retrieved image bytes to answer generation
    - Task 7: Render images in the search results UI
  - Manual verification (after Task 7)

### [docs/superpowers/plans/2026-11-11-golden-set.md](docs/superpowers/plans/2026-11-11-golden-set.md)
- Golden Set + Retrieval Measurement Implementation Plan
  - Global Constraints
  - Review Focus
    - Task 1: Golden case model and loader
    - Task 2: Matching and metrics
    - Task 3: Question proposal script
    - Task 4: Measurement script and baseline report
  - Manual steps (after Task 4 — the human's part)

### [docs/superpowers/plans/2026-11-17-answer-eval.md](docs/superpowers/plans/2026-11-17-answer-eval.md)
- Answer Evaluation (LLM-judged) Implementation Plan
  - Global Constraints
  - Review Focus
    - Task 1: Pure answer-eval logic
    - Task 2: Measurement core — run, score, report
    - Task 3: Production wiring, CLI, report output
  - Post-implementation (human's role, per the spec)

### [docs/superpowers/specs/2026-11-08-hybrid-search-design.md](docs/superpowers/specs/2026-11-08-hybrid-search-design.md)
- Thiết kế: Hybrid Search cho RAG — Qdrant + RRF + Jina Reranker
  - 1. Mục đích & lý do
  - 2. Goals / Non-goals / Anti-goals
  - 3. Constraints
  - 4. Các hướng đã cân nhắc
    - 4.1 PDF parsing — **chọn: Docling làm chính + PyMuPDF trích ảnh**
    - 4.2 Sparse vector / BM25 song ngữ — **chọn: tự tính sparse vector**
    - 4.3 Query Translation — **chọn: Gemini dịch câu hỏi tiếng Việt sang tiếng Anh khi cần**
    - 4.4 Hợp nhất kết quả — **chọn: RRF server-side của Qdrant**
    - 4.5 Reranking — **Jina `jina-reranker-v3.5`** (người dùng chỉ định)
  - 5. Thiết kế chi tiết
    - 5.0 Pipeline tổng thể
    - 5.1 Collection Qdrant
    - 5.2 Ingest pipeline
    - 5.3 Truy vấn
    - 5.4 API (FastAPI)
    - 5.5 Web UI (1 trang, HTML/CSS/JS thuần)
    - 5.6 Cấu trúc thư mục
    - 5.7 Đánh giá
  - 6. Quyết định người dùng đã chốt
  - 7. Còn lại cho builder (tự quyết, không cần hỏi lại)
  - 8. Rủi ro & giới hạn đã biết
  - 9. Các quyết định chốt trong lúc review (builder check, 2026-11-08)
  - 10. Đã chốt (2026-11-08)
  - 11. Gate OCR cho ảnh minh họa (phase 2, theo yêu cầu người dùng)

### [docs/superpowers/specs/2026-11-10-image-captioning-design.md](docs/superpowers/specs/2026-11-10-image-captioning-design.md)
- Image captioning + embedding — short design
  - Intent / why
  - Goals
  - Non-goals
  - Anti-goals (failure modes to avoid)
  - Approaches considered
  - Decided
  - Left to the builder

### [docs/superpowers/specs/2026-11-11-golden-set-design.md](docs/superpowers/specs/2026-11-11-golden-set-design.md)
- Golden set + retrieval measurement — short design
  - Intent / why
  - Goals
  - Non-goals
  - Anti-goals (failure modes to avoid)
  - Approaches considered
  - Decided
  - Left to the builder
  - Human's role in the loop

### [docs/superpowers/specs/2026-11-17-answer-eval-design.md](docs/superpowers/specs/2026-11-17-answer-eval-design.md)
- Answer evaluation (LLM-judged, source-grounded) — short design
  - Intent / why
  - Goals
  - Non-goals
  - Anti-goals (failure modes to avoid)
  - Approaches considered
  - Decided
  - Builder-check resolutions (executor's calls, for the approver to review)
  - Left to the builder
  - Human's role in the loop

### [final.md](final.md)
- Project File Guide
  - Project root
  - Application package (`app/`)
    - Application entry points and HTTP API
    - Core infrastructure (`app/core/`)
    - Document ingestion (`app/ingest/`)
    - Search and answer generation (`app/search/`)
    - Evaluation logic and word lists
  - Data (`data/`)
  - Web interface (`web/`)
  - Utility scripts (`scripts/`)
  - Tests (`tests/`)
    - Shared and top-level tests
    - API tests (`tests/api/`)
    - Core tests (`tests/core/`)
    - Ingestion tests (`tests/ingest/`)
    - Search tests (`tests/search/`)
    - Evaluation tests (`tests/evaluation/`)
    - Integration tests (`tests/integration/`)
  - Design and operational documentation (`docs/`)
  - Local workspace files not tracked by Git

### [FUNCTION_INVENTORY.md](FUNCTION_INVENTORY.md)
- Function and File Inventory
  - Summary
  - Markdown Files
    - [.claude/worktrees/agent-a24b97f19f79ab885/docs/debug-scripts.md](.claude/worktrees/agent-a24b97f19f79ab885/docs/debug-scripts.md)
    - [.claude/worktrees/agent-a24b97f19f79ab885/docs/superpowers/evaluations/2026-11-08-ingest-spike.md](.claude/worktrees/agent-a24b97f19f79ab885/docs/superpowers/evaluations/2026-11-08-ingest-spike.md)
    - [.claude/worktrees/agent-a24b97f19f79ab885/docs/superpowers/evaluations/2026-11-17-retrieval-baseline.md](.claude/worktrees/agent-a24b97f19f79ab885/docs/superpowers/evaluations/2026-11-17-retrieval-baseline.md)
    - [.claude/worktrees/agent-a24b97f19f79ab885/docs/superpowers/evaluations/2026-11-18-answer-baseline.md](.claude/worktrees/agent-a24b97f19f79ab885/docs/superpowers/evaluations/2026-11-18-answer-baseline.md)
    - [.claude/worktrees/agent-a24b97f19f79ab885/docs/superpowers/evaluations/ingest-spike-report.md](.claude/worktrees/agent-a24b97f19f79ab885/docs/superpowers/evaluations/ingest-spike-report.md)
    - [.claude/worktrees/agent-a24b97f19f79ab885/docs/superpowers/plans/2026-11-08-hybrid-search-implementation.md](.claude/worktrees/agent-a24b97f19f79ab885/docs/superpowers/plans/2026-11-08-hybrid-search-implementation.md)
    - [.claude/worktrees/agent-a24b97f19f79ab885/docs/superpowers/plans/2026-11-10-image-captioning.md](.claude/worktrees/agent-a24b97f19f79ab885/docs/superpowers/plans/2026-11-10-image-captioning.md)
    - [.claude/worktrees/agent-a24b97f19f79ab885/docs/superpowers/plans/2026-11-11-golden-set.md](.claude/worktrees/agent-a24b97f19f79ab885/docs/superpowers/plans/2026-11-11-golden-set.md)
    - [.claude/worktrees/agent-a24b97f19f79ab885/docs/superpowers/plans/2026-11-17-answer-eval.md](.claude/worktrees/agent-a24b97f19f79ab885/docs/superpowers/plans/2026-11-17-answer-eval.md)
    - [.claude/worktrees/agent-a24b97f19f79ab885/docs/superpowers/specs/2026-11-08-hybrid-search-design.md](.claude/worktrees/agent-a24b97f19f79ab885/docs/superpowers/specs/2026-11-08-hybrid-search-design.md)
    - [.claude/worktrees/agent-a24b97f19f79ab885/docs/superpowers/specs/2026-11-10-image-captioning-design.md](.claude/worktrees/agent-a24b97f19f79ab885/docs/superpowers/specs/2026-11-10-image-captioning-design.md)
    - [.claude/worktrees/agent-a24b97f19f79ab885/docs/superpowers/specs/2026-11-11-golden-set-design.md](.claude/worktrees/agent-a24b97f19f79ab885/docs/superpowers/specs/2026-11-11-golden-set-design.md)
    - [.claude/worktrees/agent-a24b97f19f79ab885/docs/superpowers/specs/2026-11-17-answer-eval-design.md](.claude/worktrees/agent-a24b97f19f79ab885/docs/superpowers/specs/2026-11-17-answer-eval-design.md)
    - [.claude/worktrees/agent-a24b97f19f79ab885/README.md](.claude/worktrees/agent-a24b97f19f79ab885/README.md)
    - [.claude/worktrees/agent-aa641d159ae15f871/docs/debug-scripts.md](.claude/worktrees/agent-aa641d159ae15f871/docs/debug-scripts.md)
    - [.claude/worktrees/agent-aa641d159ae15f871/docs/superpowers/evaluations/2026-11-08-ingest-spike.md](.claude/worktrees/agent-aa641d159ae15f871/docs/superpowers/evaluations/2026-11-08-ingest-spike.md)
    - [.claude/worktrees/agent-aa641d159ae15f871/docs/superpowers/evaluations/2026-11-17-retrieval-baseline.md](.claude/worktrees/agent-aa641d159ae15f871/docs/superpowers/evaluations/2026-11-17-retrieval-baseline.md)
    - [.claude/worktrees/agent-aa641d159ae15f871/docs/superpowers/evaluations/2026-11-18-answer-baseline.md](.claude/worktrees/agent-aa641d159ae15f871/docs/superpowers/evaluations/2026-11-18-answer-baseline.md)
    - [.claude/worktrees/agent-aa641d159ae15f871/docs/superpowers/evaluations/ingest-spike-report.md](.claude/worktrees/agent-aa641d159ae15f871/docs/superpowers/evaluations/ingest-spike-report.md)
    - [.claude/worktrees/agent-aa641d159ae15f871/docs/superpowers/plans/2026-11-08-hybrid-search-implementation.md](.claude/worktrees/agent-aa641d159ae15f871/docs/superpowers/plans/2026-11-08-hybrid-search-implementation.md)
    - [.claude/worktrees/agent-aa641d159ae15f871/docs/superpowers/plans/2026-11-10-image-captioning.md](.claude/worktrees/agent-aa641d159ae15f871/docs/superpowers/plans/2026-11-10-image-captioning.md)
    - [.claude/worktrees/agent-aa641d159ae15f871/docs/superpowers/plans/2026-11-11-golden-set.md](.claude/worktrees/agent-aa641d159ae15f871/docs/superpowers/plans/2026-11-11-golden-set.md)
    - [.claude/worktrees/agent-aa641d159ae15f871/docs/superpowers/plans/2026-11-17-answer-eval.md](.claude/worktrees/agent-aa641d159ae15f871/docs/superpowers/plans/2026-11-17-answer-eval.md)
    - [.claude/worktrees/agent-aa641d159ae15f871/docs/superpowers/specs/2026-11-08-hybrid-search-design.md](.claude/worktrees/agent-aa641d159ae15f871/docs/superpowers/specs/2026-11-08-hybrid-search-design.md)
    - [.claude/worktrees/agent-aa641d159ae15f871/docs/superpowers/specs/2026-11-10-image-captioning-design.md](.claude/worktrees/agent-aa641d159ae15f871/docs/superpowers/specs/2026-11-10-image-captioning-design.md)
    - [.claude/worktrees/agent-aa641d159ae15f871/docs/superpowers/specs/2026-11-11-golden-set-design.md](.claude/worktrees/agent-aa641d159ae15f871/docs/superpowers/specs/2026-11-11-golden-set-design.md)
    - [.claude/worktrees/agent-aa641d159ae15f871/docs/superpowers/specs/2026-11-17-answer-eval-design.md](.claude/worktrees/agent-aa641d159ae15f871/docs/superpowers/specs/2026-11-17-answer-eval-design.md)
    - [.claude/worktrees/agent-aa641d159ae15f871/README.md](.claude/worktrees/agent-aa641d159ae15f871/README.md)
    - [.claude/worktrees/local-chat-ui/docs/debug-scripts.md](.claude/worktrees/local-chat-ui/docs/debug-scripts.md)
    - [.claude/worktrees/local-chat-ui/docs/superpowers/evaluations/2026-11-08-ingest-spike.md](.claude/worktrees/local-chat-ui/docs/superpowers/evaluations/2026-11-08-ingest-spike.md)
    - [.claude/worktrees/local-chat-ui/docs/superpowers/evaluations/2026-11-17-retrieval-baseline.md](.claude/worktrees/local-chat-ui/docs/superpowers/evaluations/2026-11-17-retrieval-baseline.md)
    - [.claude/worktrees/local-chat-ui/docs/superpowers/evaluations/2026-11-18-answer-baseline.md](.claude/worktrees/local-chat-ui/docs/superpowers/evaluations/2026-11-18-answer-baseline.md)
    - [.claude/worktrees/local-chat-ui/docs/superpowers/evaluations/ingest-spike-report.md](.claude/worktrees/local-chat-ui/docs/superpowers/evaluations/ingest-spike-report.md)
    - [.claude/worktrees/local-chat-ui/docs/superpowers/plans/2026-11-08-hybrid-search-implementation.md](.claude/worktrees/local-chat-ui/docs/superpowers/plans/2026-11-08-hybrid-search-implementation.md)
    - [.claude/worktrees/local-chat-ui/docs/superpowers/plans/2026-11-10-image-captioning.md](.claude/worktrees/local-chat-ui/docs/superpowers/plans/2026-11-10-image-captioning.md)
    - [.claude/worktrees/local-chat-ui/docs/superpowers/plans/2026-11-11-golden-set.md](.claude/worktrees/local-chat-ui/docs/superpowers/plans/2026-11-11-golden-set.md)
    - [.claude/worktrees/local-chat-ui/docs/superpowers/plans/2026-11-17-answer-eval.md](.claude/worktrees/local-chat-ui/docs/superpowers/plans/2026-11-17-answer-eval.md)
    - [.claude/worktrees/local-chat-ui/docs/superpowers/specs/2026-11-08-hybrid-search-design.md](.claude/worktrees/local-chat-ui/docs/superpowers/specs/2026-11-08-hybrid-search-design.md)
    - [.claude/worktrees/local-chat-ui/docs/superpowers/specs/2026-11-10-image-captioning-design.md](.claude/worktrees/local-chat-ui/docs/superpowers/specs/2026-11-10-image-captioning-design.md)
    - [.claude/worktrees/local-chat-ui/docs/superpowers/specs/2026-11-11-golden-set-design.md](.claude/worktrees/local-chat-ui/docs/superpowers/specs/2026-11-11-golden-set-design.md)
    - [.claude/worktrees/local-chat-ui/docs/superpowers/specs/2026-11-17-answer-eval-design.md](.claude/worktrees/local-chat-ui/docs/superpowers/specs/2026-11-17-answer-eval-design.md)
    - [.claude/worktrees/local-chat-ui/README.md](.claude/worktrees/local-chat-ui/README.md)
    - [.pytest_cache/README.md](.pytest_cache/README.md)
    - [.superpowers/sdd/hybrid-search-plan/progress.md](.superpowers/sdd/hybrid-search-plan/progress.md)
    - [docs/debug-scripts.md](docs/debug-scripts.md)
    - [docs/superpowers/evaluations/2026-11-08-ingest-spike.md](docs/superpowers/evaluations/2026-11-08-ingest-spike.md)
    - [docs/superpowers/evaluations/2026-11-17-retrieval-baseline.md](docs/superpowers/evaluations/2026-11-17-retrieval-baseline.md)
    - [docs/superpowers/evaluations/2026-11-18-answer-baseline.md](docs/superpowers/evaluations/2026-11-18-answer-baseline.md)
    - [docs/superpowers/evaluations/ingest-spike-report.md](docs/superpowers/evaluations/ingest-spike-report.md)
    - [docs/superpowers/plans/2026-11-08-hybrid-search-implementation.md](docs/superpowers/plans/2026-11-08-hybrid-search-implementation.md)
    - [docs/superpowers/plans/2026-11-10-image-captioning.md](docs/superpowers/plans/2026-11-10-image-captioning.md)
    - [docs/superpowers/plans/2026-11-11-golden-set.md](docs/superpowers/plans/2026-11-11-golden-set.md)
    - [docs/superpowers/plans/2026-11-17-answer-eval.md](docs/superpowers/plans/2026-11-17-answer-eval.md)
    - [docs/superpowers/specs/2026-11-08-hybrid-search-design.md](docs/superpowers/specs/2026-11-08-hybrid-search-design.md)
    - [docs/superpowers/specs/2026-11-10-image-captioning-design.md](docs/superpowers/specs/2026-11-10-image-captioning-design.md)
    - [docs/superpowers/specs/2026-11-11-golden-set-design.md](docs/superpowers/specs/2026-11-11-golden-set-design.md)
    - [docs/superpowers/specs/2026-11-17-answer-eval-design.md](docs/superpowers/specs/2026-11-17-answer-eval-design.md)
    - [final.md](final.md)
    - [README.md](README.md)
  - Python Functions and Classes
    - [.claude/worktrees/agent-a24b97f19f79ab885/app/api/docs.py](.claude/worktrees/agent-a24b97f19f79ab885/app/api/docs.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/app/api/health.py](.claude/worktrees/agent-a24b97f19f79ab885/app/api/health.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/app/api/ingest.py](.claude/worktrees/agent-a24b97f19f79ab885/app/api/ingest.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/app/api/search.py](.claude/worktrees/agent-a24b97f19f79ab885/app/api/search.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/app/cli.py](.claude/worktrees/agent-a24b97f19f79ab885/app/cli.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/app/core/config.py](.claude/worktrees/agent-a24b97f19f79ab885/app/core/config.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/app/core/health.py](.claude/worktrees/agent-a24b97f19f79ab885/app/core/health.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/app/core/identity.py](.claude/worktrees/agent-a24b97f19f79ab885/app/core/identity.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/app/core/qdrant.py](.claude/worktrees/agent-a24b97f19f79ab885/app/core/qdrant.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/app/core/retry.py](.claude/worktrees/agent-a24b97f19f79ab885/app/core/retry.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/app/evaluation/answer_eval.py](.claude/worktrees/agent-a24b97f19f79ab885/app/evaluation/answer_eval.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/app/evaluation/retrieval_eval.py](.claude/worktrees/agent-a24b97f19f79ab885/app/evaluation/retrieval_eval.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/app/ingest/caption.py](.claude/worktrees/agent-a24b97f19f79ab885/app/ingest/caption.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/app/ingest/chunk.py](.claude/worktrees/agent-a24b97f19f79ab885/app/ingest/chunk.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/app/ingest/embed.py](.claude/worktrees/agent-a24b97f19f79ab885/app/ingest/embed.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/app/ingest/images.py](.claude/worktrees/agent-a24b97f19f79ab885/app/ingest/images.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/app/ingest/parse.py](.claude/worktrees/agent-a24b97f19f79ab885/app/ingest/parse.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/app/ingest/pipeline.py](.claude/worktrees/agent-a24b97f19f79ab885/app/ingest/pipeline.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/app/ingest/sparse.py](.claude/worktrees/agent-a24b97f19f79ab885/app/ingest/sparse.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/app/ingest/store.py](.claude/worktrees/agent-a24b97f19f79ab885/app/ingest/store.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/app/main.py](.claude/worktrees/agent-a24b97f19f79ab885/app/main.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/app/search/answer.py](.claude/worktrees/agent-a24b97f19f79ab885/app/search/answer.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/app/search/hybrid.py](.claude/worktrees/agent-a24b97f19f79ab885/app/search/hybrid.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/app/search/rerank.py](.claude/worktrees/agent-a24b97f19f79ab885/app/search/rerank.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/app/search/translation.py](.claude/worktrees/agent-a24b97f19f79ab885/app/search/translation.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/scripts/diag_answer.py](.claude/worktrees/agent-a24b97f19f79ab885/scripts/diag_answer.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/scripts/diag_table_answer.py](.claude/worktrees/agent-a24b97f19f79ab885/scripts/diag_table_answer.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/scripts/evaluate_parsing.py](.claude/worktrees/agent-a24b97f19f79ab885/scripts/evaluate_parsing.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/scripts/evaluation_helpers.py](.claude/worktrees/agent-a24b97f19f79ab885/scripts/evaluation_helpers.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/scripts/measure_answers.py](.claude/worktrees/agent-a24b97f19f79ab885/scripts/measure_answers.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/scripts/measure_retrieval.py](.claude/worktrees/agent-a24b97f19f79ab885/scripts/measure_retrieval.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/scripts/propose_golden_questions.py](.claude/worktrees/agent-a24b97f19f79ab885/scripts/propose_golden_questions.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/tests/api/test_docs.py](.claude/worktrees/agent-a24b97f19f79ab885/tests/api/test_docs.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/tests/api/test_ingest.py](.claude/worktrees/agent-a24b97f19f79ab885/tests/api/test_ingest.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/tests/api/test_search.py](.claude/worktrees/agent-a24b97f19f79ab885/tests/api/test_search.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/tests/conftest.py](.claude/worktrees/agent-a24b97f19f79ab885/tests/conftest.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/tests/core/test_qdrant.py](.claude/worktrees/agent-a24b97f19f79ab885/tests/core/test_qdrant.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/tests/core/test_retry.py](.claude/worktrees/agent-a24b97f19f79ab885/tests/core/test_retry.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/tests/evaluation/test_answer_eval.py](.claude/worktrees/agent-a24b97f19f79ab885/tests/evaluation/test_answer_eval.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/tests/evaluation/test_evaluation_helpers.py](.claude/worktrees/agent-a24b97f19f79ab885/tests/evaluation/test_evaluation_helpers.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/tests/evaluation/test_measure_answers.py](.claude/worktrees/agent-a24b97f19f79ab885/tests/evaluation/test_measure_answers.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/tests/evaluation/test_measure_retrieval.py](.claude/worktrees/agent-a24b97f19f79ab885/tests/evaluation/test_measure_retrieval.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/tests/evaluation/test_propose_questions.py](.claude/worktrees/agent-a24b97f19f79ab885/tests/evaluation/test_propose_questions.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/tests/evaluation/test_retrieval_eval.py](.claude/worktrees/agent-a24b97f19f79ab885/tests/evaluation/test_retrieval_eval.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/tests/ingest/fixtures_builders.py](.claude/worktrees/agent-a24b97f19f79ab885/tests/ingest/fixtures_builders.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/tests/ingest/test_caption.py](.claude/worktrees/agent-a24b97f19f79ab885/tests/ingest/test_caption.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/tests/ingest/test_chunk.py](.claude/worktrees/agent-a24b97f19f79ab885/tests/ingest/test_chunk.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/tests/ingest/test_embed.py](.claude/worktrees/agent-a24b97f19f79ab885/tests/ingest/test_embed.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/tests/ingest/test_images.py](.claude/worktrees/agent-a24b97f19f79ab885/tests/ingest/test_images.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/tests/ingest/test_language_detection.py](.claude/worktrees/agent-a24b97f19f79ab885/tests/ingest/test_language_detection.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/tests/ingest/test_parse.py](.claude/worktrees/agent-a24b97f19f79ab885/tests/ingest/test_parse.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/tests/ingest/test_pipeline.py](.claude/worktrees/agent-a24b97f19f79ab885/tests/ingest/test_pipeline.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/tests/ingest/test_sparse.py](.claude/worktrees/agent-a24b97f19f79ab885/tests/ingest/test_sparse.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/tests/ingest/test_store.py](.claude/worktrees/agent-a24b97f19f79ab885/tests/ingest/test_store.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/tests/integration/test_local_smoke.py](.claude/worktrees/agent-a24b97f19f79ab885/tests/integration/test_local_smoke.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/tests/search/test_answer.py](.claude/worktrees/agent-a24b97f19f79ab885/tests/search/test_answer.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/tests/search/test_hybrid.py](.claude/worktrees/agent-a24b97f19f79ab885/tests/search/test_hybrid.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/tests/search/test_rerank.py](.claude/worktrees/agent-a24b97f19f79ab885/tests/search/test_rerank.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/tests/search/test_translation.py](.claude/worktrees/agent-a24b97f19f79ab885/tests/search/test_translation.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/tests/test_cli.py](.claude/worktrees/agent-a24b97f19f79ab885/tests/test_cli.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/tests/test_config.py](.claude/worktrees/agent-a24b97f19f79ab885/tests/test_config.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/tests/test_health.py](.claude/worktrees/agent-a24b97f19f79ab885/tests/test_health.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/tests/test_identity.py](.claude/worktrees/agent-a24b97f19f79ab885/tests/test_identity.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/tests/test_main_wiring.py](.claude/worktrees/agent-a24b97f19f79ab885/tests/test_main_wiring.py)
    - [.claude/worktrees/agent-a24b97f19f79ab885/tests/test_web_contract.py](.claude/worktrees/agent-a24b97f19f79ab885/tests/test_web_contract.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/app/api/docs.py](.claude/worktrees/agent-aa641d159ae15f871/app/api/docs.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/app/api/health.py](.claude/worktrees/agent-aa641d159ae15f871/app/api/health.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/app/api/ingest.py](.claude/worktrees/agent-aa641d159ae15f871/app/api/ingest.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/app/api/search.py](.claude/worktrees/agent-aa641d159ae15f871/app/api/search.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/app/cli.py](.claude/worktrees/agent-aa641d159ae15f871/app/cli.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/app/core/config.py](.claude/worktrees/agent-aa641d159ae15f871/app/core/config.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/app/core/health.py](.claude/worktrees/agent-aa641d159ae15f871/app/core/health.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/app/core/identity.py](.claude/worktrees/agent-aa641d159ae15f871/app/core/identity.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/app/core/qdrant.py](.claude/worktrees/agent-aa641d159ae15f871/app/core/qdrant.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/app/core/retry.py](.claude/worktrees/agent-aa641d159ae15f871/app/core/retry.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/app/evaluation/answer_eval.py](.claude/worktrees/agent-aa641d159ae15f871/app/evaluation/answer_eval.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/app/evaluation/retrieval_eval.py](.claude/worktrees/agent-aa641d159ae15f871/app/evaluation/retrieval_eval.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/app/ingest/caption.py](.claude/worktrees/agent-aa641d159ae15f871/app/ingest/caption.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/app/ingest/chunk.py](.claude/worktrees/agent-aa641d159ae15f871/app/ingest/chunk.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/app/ingest/embed.py](.claude/worktrees/agent-aa641d159ae15f871/app/ingest/embed.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/app/ingest/images.py](.claude/worktrees/agent-aa641d159ae15f871/app/ingest/images.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/app/ingest/parse.py](.claude/worktrees/agent-aa641d159ae15f871/app/ingest/parse.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/app/ingest/pipeline.py](.claude/worktrees/agent-aa641d159ae15f871/app/ingest/pipeline.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/app/ingest/sparse.py](.claude/worktrees/agent-aa641d159ae15f871/app/ingest/sparse.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/app/ingest/store.py](.claude/worktrees/agent-aa641d159ae15f871/app/ingest/store.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/app/main.py](.claude/worktrees/agent-aa641d159ae15f871/app/main.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/app/search/answer.py](.claude/worktrees/agent-aa641d159ae15f871/app/search/answer.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/app/search/hybrid.py](.claude/worktrees/agent-aa641d159ae15f871/app/search/hybrid.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/app/search/rerank.py](.claude/worktrees/agent-aa641d159ae15f871/app/search/rerank.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/app/search/translation.py](.claude/worktrees/agent-aa641d159ae15f871/app/search/translation.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/scripts/diag_answer.py](.claude/worktrees/agent-aa641d159ae15f871/scripts/diag_answer.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/scripts/diag_table_answer.py](.claude/worktrees/agent-aa641d159ae15f871/scripts/diag_table_answer.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/scripts/evaluate_parsing.py](.claude/worktrees/agent-aa641d159ae15f871/scripts/evaluate_parsing.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/scripts/evaluation_helpers.py](.claude/worktrees/agent-aa641d159ae15f871/scripts/evaluation_helpers.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/scripts/measure_answers.py](.claude/worktrees/agent-aa641d159ae15f871/scripts/measure_answers.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/scripts/measure_retrieval.py](.claude/worktrees/agent-aa641d159ae15f871/scripts/measure_retrieval.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/scripts/propose_golden_questions.py](.claude/worktrees/agent-aa641d159ae15f871/scripts/propose_golden_questions.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/tests/api/test_docs.py](.claude/worktrees/agent-aa641d159ae15f871/tests/api/test_docs.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/tests/api/test_ingest.py](.claude/worktrees/agent-aa641d159ae15f871/tests/api/test_ingest.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/tests/api/test_search.py](.claude/worktrees/agent-aa641d159ae15f871/tests/api/test_search.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/tests/conftest.py](.claude/worktrees/agent-aa641d159ae15f871/tests/conftest.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/tests/core/test_qdrant.py](.claude/worktrees/agent-aa641d159ae15f871/tests/core/test_qdrant.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/tests/core/test_retry.py](.claude/worktrees/agent-aa641d159ae15f871/tests/core/test_retry.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/tests/evaluation/test_answer_eval.py](.claude/worktrees/agent-aa641d159ae15f871/tests/evaluation/test_answer_eval.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/tests/evaluation/test_evaluation_helpers.py](.claude/worktrees/agent-aa641d159ae15f871/tests/evaluation/test_evaluation_helpers.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/tests/evaluation/test_measure_answers.py](.claude/worktrees/agent-aa641d159ae15f871/tests/evaluation/test_measure_answers.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/tests/evaluation/test_measure_retrieval.py](.claude/worktrees/agent-aa641d159ae15f871/tests/evaluation/test_measure_retrieval.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/tests/evaluation/test_propose_questions.py](.claude/worktrees/agent-aa641d159ae15f871/tests/evaluation/test_propose_questions.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/tests/evaluation/test_retrieval_eval.py](.claude/worktrees/agent-aa641d159ae15f871/tests/evaluation/test_retrieval_eval.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/tests/ingest/fixtures_builders.py](.claude/worktrees/agent-aa641d159ae15f871/tests/ingest/fixtures_builders.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/tests/ingest/test_caption.py](.claude/worktrees/agent-aa641d159ae15f871/tests/ingest/test_caption.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/tests/ingest/test_chunk.py](.claude/worktrees/agent-aa641d159ae15f871/tests/ingest/test_chunk.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/tests/ingest/test_embed.py](.claude/worktrees/agent-aa641d159ae15f871/tests/ingest/test_embed.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/tests/ingest/test_images.py](.claude/worktrees/agent-aa641d159ae15f871/tests/ingest/test_images.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/tests/ingest/test_language_detection.py](.claude/worktrees/agent-aa641d159ae15f871/tests/ingest/test_language_detection.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/tests/ingest/test_parse.py](.claude/worktrees/agent-aa641d159ae15f871/tests/ingest/test_parse.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/tests/ingest/test_pipeline.py](.claude/worktrees/agent-aa641d159ae15f871/tests/ingest/test_pipeline.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/tests/ingest/test_sparse.py](.claude/worktrees/agent-aa641d159ae15f871/tests/ingest/test_sparse.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/tests/ingest/test_store.py](.claude/worktrees/agent-aa641d159ae15f871/tests/ingest/test_store.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/tests/integration/test_local_smoke.py](.claude/worktrees/agent-aa641d159ae15f871/tests/integration/test_local_smoke.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/tests/search/test_answer.py](.claude/worktrees/agent-aa641d159ae15f871/tests/search/test_answer.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/tests/search/test_hybrid.py](.claude/worktrees/agent-aa641d159ae15f871/tests/search/test_hybrid.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/tests/search/test_rerank.py](.claude/worktrees/agent-aa641d159ae15f871/tests/search/test_rerank.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/tests/search/test_translation.py](.claude/worktrees/agent-aa641d159ae15f871/tests/search/test_translation.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/tests/test_cli.py](.claude/worktrees/agent-aa641d159ae15f871/tests/test_cli.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/tests/test_config.py](.claude/worktrees/agent-aa641d159ae15f871/tests/test_config.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/tests/test_health.py](.claude/worktrees/agent-aa641d159ae15f871/tests/test_health.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/tests/test_identity.py](.claude/worktrees/agent-aa641d159ae15f871/tests/test_identity.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/tests/test_main_wiring.py](.claude/worktrees/agent-aa641d159ae15f871/tests/test_main_wiring.py)
    - [.claude/worktrees/agent-aa641d159ae15f871/tests/test_web_contract.py](.claude/worktrees/agent-aa641d159ae15f871/tests/test_web_contract.py)
    - [.claude/worktrees/local-chat-ui/app/api/docs.py](.claude/worktrees/local-chat-ui/app/api/docs.py)
    - [.claude/worktrees/local-chat-ui/app/api/health.py](.claude/worktrees/local-chat-ui/app/api/health.py)
    - [.claude/worktrees/local-chat-ui/app/api/ingest.py](.claude/worktrees/local-chat-ui/app/api/ingest.py)
    - [.claude/worktrees/local-chat-ui/app/api/search.py](.claude/worktrees/local-chat-ui/app/api/search.py)
    - [.claude/worktrees/local-chat-ui/app/cli.py](.claude/worktrees/local-chat-ui/app/cli.py)
    - [.claude/worktrees/local-chat-ui/app/core/config.py](.claude/worktrees/local-chat-ui/app/core/config.py)
    - [.claude/worktrees/local-chat-ui/app/core/health.py](.claude/worktrees/local-chat-ui/app/core/health.py)
    - [.claude/worktrees/local-chat-ui/app/core/identity.py](.claude/worktrees/local-chat-ui/app/core/identity.py)
    - [.claude/worktrees/local-chat-ui/app/core/qdrant.py](.claude/worktrees/local-chat-ui/app/core/qdrant.py)
    - [.claude/worktrees/local-chat-ui/app/core/retry.py](.claude/worktrees/local-chat-ui/app/core/retry.py)
    - [.claude/worktrees/local-chat-ui/app/evaluation/answer_eval.py](.claude/worktrees/local-chat-ui/app/evaluation/answer_eval.py)
    - [.claude/worktrees/local-chat-ui/app/evaluation/retrieval_eval.py](.claude/worktrees/local-chat-ui/app/evaluation/retrieval_eval.py)
    - [.claude/worktrees/local-chat-ui/app/ingest/caption.py](.claude/worktrees/local-chat-ui/app/ingest/caption.py)
    - [.claude/worktrees/local-chat-ui/app/ingest/chunk.py](.claude/worktrees/local-chat-ui/app/ingest/chunk.py)
    - [.claude/worktrees/local-chat-ui/app/ingest/embed.py](.claude/worktrees/local-chat-ui/app/ingest/embed.py)
    - [.claude/worktrees/local-chat-ui/app/ingest/images.py](.claude/worktrees/local-chat-ui/app/ingest/images.py)
    - [.claude/worktrees/local-chat-ui/app/ingest/parse.py](.claude/worktrees/local-chat-ui/app/ingest/parse.py)
    - [.claude/worktrees/local-chat-ui/app/ingest/pipeline.py](.claude/worktrees/local-chat-ui/app/ingest/pipeline.py)
    - [.claude/worktrees/local-chat-ui/app/ingest/sparse.py](.claude/worktrees/local-chat-ui/app/ingest/sparse.py)
    - [.claude/worktrees/local-chat-ui/app/ingest/store.py](.claude/worktrees/local-chat-ui/app/ingest/store.py)
    - [.claude/worktrees/local-chat-ui/app/main.py](.claude/worktrees/local-chat-ui/app/main.py)
    - [.claude/worktrees/local-chat-ui/app/search/answer.py](.claude/worktrees/local-chat-ui/app/search/answer.py)
    - [.claude/worktrees/local-chat-ui/app/search/hybrid.py](.claude/worktrees/local-chat-ui/app/search/hybrid.py)
    - [.claude/worktrees/local-chat-ui/app/search/rerank.py](.claude/worktrees/local-chat-ui/app/search/rerank.py)
    - [.claude/worktrees/local-chat-ui/app/search/translation.py](.claude/worktrees/local-chat-ui/app/search/translation.py)
    - [.claude/worktrees/local-chat-ui/scripts/diag_answer.py](.claude/worktrees/local-chat-ui/scripts/diag_answer.py)
    - [.claude/worktrees/local-chat-ui/scripts/diag_table_answer.py](.claude/worktrees/local-chat-ui/scripts/diag_table_answer.py)
    - [.claude/worktrees/local-chat-ui/scripts/evaluate_parsing.py](.claude/worktrees/local-chat-ui/scripts/evaluate_parsing.py)
    - [.claude/worktrees/local-chat-ui/scripts/evaluation_helpers.py](.claude/worktrees/local-chat-ui/scripts/evaluation_helpers.py)
    - [.claude/worktrees/local-chat-ui/scripts/measure_answers.py](.claude/worktrees/local-chat-ui/scripts/measure_answers.py)
    - [.claude/worktrees/local-chat-ui/scripts/measure_retrieval.py](.claude/worktrees/local-chat-ui/scripts/measure_retrieval.py)
    - [.claude/worktrees/local-chat-ui/scripts/propose_golden_questions.py](.claude/worktrees/local-chat-ui/scripts/propose_golden_questions.py)
    - [.claude/worktrees/local-chat-ui/tests/api/test_docs.py](.claude/worktrees/local-chat-ui/tests/api/test_docs.py)
    - [.claude/worktrees/local-chat-ui/tests/api/test_ingest.py](.claude/worktrees/local-chat-ui/tests/api/test_ingest.py)
    - [.claude/worktrees/local-chat-ui/tests/api/test_search.py](.claude/worktrees/local-chat-ui/tests/api/test_search.py)
    - [.claude/worktrees/local-chat-ui/tests/conftest.py](.claude/worktrees/local-chat-ui/tests/conftest.py)
    - [.claude/worktrees/local-chat-ui/tests/core/test_qdrant.py](.claude/worktrees/local-chat-ui/tests/core/test_qdrant.py)
    - [.claude/worktrees/local-chat-ui/tests/core/test_retry.py](.claude/worktrees/local-chat-ui/tests/core/test_retry.py)
    - [.claude/worktrees/local-chat-ui/tests/evaluation/test_answer_eval.py](.claude/worktrees/local-chat-ui/tests/evaluation/test_answer_eval.py)
    - [.claude/worktrees/local-chat-ui/tests/evaluation/test_evaluation_helpers.py](.claude/worktrees/local-chat-ui/tests/evaluation/test_evaluation_helpers.py)
    - [.claude/worktrees/local-chat-ui/tests/evaluation/test_measure_answers.py](.claude/worktrees/local-chat-ui/tests/evaluation/test_measure_answers.py)
    - [.claude/worktrees/local-chat-ui/tests/evaluation/test_measure_retrieval.py](.claude/worktrees/local-chat-ui/tests/evaluation/test_measure_retrieval.py)
    - [.claude/worktrees/local-chat-ui/tests/evaluation/test_propose_questions.py](.claude/worktrees/local-chat-ui/tests/evaluation/test_propose_questions.py)
    - [.claude/worktrees/local-chat-ui/tests/evaluation/test_retrieval_eval.py](.claude/worktrees/local-chat-ui/tests/evaluation/test_retrieval_eval.py)
    - [.claude/worktrees/local-chat-ui/tests/ingest/fixtures_builders.py](.claude/worktrees/local-chat-ui/tests/ingest/fixtures_builders.py)
    - [.claude/worktrees/local-chat-ui/tests/ingest/test_caption.py](.claude/worktrees/local-chat-ui/tests/ingest/test_caption.py)
    - [.claude/worktrees/local-chat-ui/tests/ingest/test_chunk.py](.claude/worktrees/local-chat-ui/tests/ingest/test_chunk.py)
    - [.claude/worktrees/local-chat-ui/tests/ingest/test_embed.py](.claude/worktrees/local-chat-ui/tests/ingest/test_embed.py)
    - [.claude/worktrees/local-chat-ui/tests/ingest/test_images.py](.claude/worktrees/local-chat-ui/tests/ingest/test_images.py)
    - [.claude/worktrees/local-chat-ui/tests/ingest/test_language_detection.py](.claude/worktrees/local-chat-ui/tests/ingest/test_language_detection.py)
    - [.claude/worktrees/local-chat-ui/tests/ingest/test_parse.py](.claude/worktrees/local-chat-ui/tests/ingest/test_parse.py)
    - [.claude/worktrees/local-chat-ui/tests/ingest/test_pipeline.py](.claude/worktrees/local-chat-ui/tests/ingest/test_pipeline.py)
    - [.claude/worktrees/local-chat-ui/tests/ingest/test_sparse.py](.claude/worktrees/local-chat-ui/tests/ingest/test_sparse.py)
    - [.claude/worktrees/local-chat-ui/tests/ingest/test_store.py](.claude/worktrees/local-chat-ui/tests/ingest/test_store.py)
    - [.claude/worktrees/local-chat-ui/tests/integration/test_local_smoke.py](.claude/worktrees/local-chat-ui/tests/integration/test_local_smoke.py)
    - [.claude/worktrees/local-chat-ui/tests/search/test_answer.py](.claude/worktrees/local-chat-ui/tests/search/test_answer.py)
    - [.claude/worktrees/local-chat-ui/tests/search/test_hybrid.py](.claude/worktrees/local-chat-ui/tests/search/test_hybrid.py)
    - [.claude/worktrees/local-chat-ui/tests/search/test_rerank.py](.claude/worktrees/local-chat-ui/tests/search/test_rerank.py)
    - [.claude/worktrees/local-chat-ui/tests/search/test_translation.py](.claude/worktrees/local-chat-ui/tests/search/test_translation.py)
    - [.claude/worktrees/local-chat-ui/tests/test_cli.py](.claude/worktrees/local-chat-ui/tests/test_cli.py)
    - [.claude/worktrees/local-chat-ui/tests/test_config.py](.claude/worktrees/local-chat-ui/tests/test_config.py)
    - [.claude/worktrees/local-chat-ui/tests/test_health.py](.claude/worktrees/local-chat-ui/tests/test_health.py)
    - [.claude/worktrees/local-chat-ui/tests/test_identity.py](.claude/worktrees/local-chat-ui/tests/test_identity.py)
    - [.claude/worktrees/local-chat-ui/tests/test_main_wiring.py](.claude/worktrees/local-chat-ui/tests/test_main_wiring.py)
    - [.claude/worktrees/local-chat-ui/tests/test_web_contract.py](.claude/worktrees/local-chat-ui/tests/test_web_contract.py)
    - [app/api/docs.py](app/api/docs.py)
    - [app/api/health.py](app/api/health.py)
    - [app/api/ingest.py](app/api/ingest.py)
    - [app/api/search.py](app/api/search.py)
    - [app/cli.py](app/cli.py)
    - [app/core/config.py](app/core/config.py)
    - [app/core/health.py](app/core/health.py)
    - [app/core/identity.py](app/core/identity.py)
    - [app/core/qdrant.py](app/core/qdrant.py)
    - [app/core/retry.py](app/core/retry.py)
    - [app/evaluation/answer_eval.py](app/evaluation/answer_eval.py)
    - [app/evaluation/retrieval_eval.py](app/evaluation/retrieval_eval.py)
    - [app/ingest/caption.py](app/ingest/caption.py)
    - [app/ingest/chunk.py](app/ingest/chunk.py)
    - [app/ingest/embed.py](app/ingest/embed.py)
    - [app/ingest/images.py](app/ingest/images.py)
    - [app/ingest/parse.py](app/ingest/parse.py)
    - [app/ingest/pipeline.py](app/ingest/pipeline.py)
    - [app/ingest/sparse.py](app/ingest/sparse.py)
    - [app/ingest/store.py](app/ingest/store.py)
    - [app/main.py](app/main.py)
    - [app/search/answer.py](app/search/answer.py)
    - [app/search/hybrid.py](app/search/hybrid.py)
    - [app/search/rerank.py](app/search/rerank.py)
    - [app/search/translation.py](app/search/translation.py)
    - [scripts/diag_answer.py](scripts/diag_answer.py)
    - [scripts/diag_table_answer.py](scripts/diag_table_answer.py)
    - [scripts/evaluate_parsing.py](scripts/evaluate_parsing.py)
    - [scripts/evaluation_helpers.py](scripts/evaluation_helpers.py)
    - [scripts/measure_answers.py](scripts/measure_answers.py)
    - [scripts/measure_retrieval.py](scripts/measure_retrieval.py)
    - [scripts/propose_golden_questions.py](scripts/propose_golden_questions.py)
    - [tests/api/test_docs.py](tests/api/test_docs.py)
    - [tests/api/test_ingest.py](tests/api/test_ingest.py)
    - [tests/api/test_search.py](tests/api/test_search.py)
    - [tests/conftest.py](tests/conftest.py)
    - [tests/core/test_qdrant.py](tests/core/test_qdrant.py)
    - [tests/core/test_retry.py](tests/core/test_retry.py)
    - [tests/evaluation/test_answer_eval.py](tests/evaluation/test_answer_eval.py)
    - [tests/evaluation/test_evaluation_helpers.py](tests/evaluation/test_evaluation_helpers.py)
    - [tests/evaluation/test_measure_answers.py](tests/evaluation/test_measure_answers.py)
    - [tests/evaluation/test_measure_retrieval.py](tests/evaluation/test_measure_retrieval.py)
    - [tests/evaluation/test_propose_questions.py](tests/evaluation/test_propose_questions.py)
    - [tests/evaluation/test_retrieval_eval.py](tests/evaluation/test_retrieval_eval.py)
    - [tests/ingest/fixtures_builders.py](tests/ingest/fixtures_builders.py)
    - [tests/ingest/test_caption.py](tests/ingest/test_caption.py)
    - [tests/ingest/test_chunk.py](tests/ingest/test_chunk.py)
    - [tests/ingest/test_embed.py](tests/ingest/test_embed.py)
    - [tests/ingest/test_images.py](tests/ingest/test_images.py)
    - [tests/ingest/test_language_detection.py](tests/ingest/test_language_detection.py)
    - [tests/ingest/test_parse.py](tests/ingest/test_parse.py)
    - [tests/ingest/test_pipeline.py](tests/ingest/test_pipeline.py)
    - [tests/ingest/test_sparse.py](tests/ingest/test_sparse.py)
    - [tests/ingest/test_store.py](tests/ingest/test_store.py)
    - [tests/integration/test_local_smoke.py](tests/integration/test_local_smoke.py)
    - [tests/search/test_answer.py](tests/search/test_answer.py)
    - [tests/search/test_hybrid.py](tests/search/test_hybrid.py)
    - [tests/search/test_rerank.py](tests/search/test_rerank.py)
    - [tests/search/test_translation.py](tests/search/test_translation.py)
    - [tests/test_cli.py](tests/test_cli.py)
    - [tests/test_config.py](tests/test_config.py)
    - [tests/test_health.py](tests/test_health.py)
    - [tests/test_identity.py](tests/test_identity.py)
    - [tests/test_main_wiring.py](tests/test_main_wiring.py)
    - [tests/test_web_contract.py](tests/test_web_contract.py)
  - JavaScript/TypeScript Functions
    - [.claude/worktrees/agent-a24b97f19f79ab885/web/app.js](.claude/worktrees/agent-a24b97f19f79ab885/web/app.js)
    - [.claude/worktrees/agent-aa641d159ae15f871/web/app.js](.claude/worktrees/agent-aa641d159ae15f871/web/app.js)
    - [.claude/worktrees/local-chat-ui/web/app.js](.claude/worktrees/local-chat-ui/web/app.js)
    - [web/app.js](web/app.js)

### [README.md](README.md)
- Hybrid Search RAG
  - Architecture
  - Setup
  - Run
  - CLI ingest
  - HTTP API
  - Tests
  - Quota / retry notes
  - Parsing spike
  - Diagnostics

## Python Functions and Classes

### [app/api/docs.py](app/api/docs.py)
- `function` `delete_doc(doc_id)` at line 17
- `function` `_cleanup_generated_images(doc_id)` at line 42

### [app/api/health.py](app/api/health.py)
- `function` `health(qdrant)` at line 12

### [app/api/ingest.py](app/api/ingest.py)
- `function` `_sanitize_filename(name)` at line 21
- `async function` `post_ingest(files)` at line 29

### [app/api/search.py](app/api/search.py)
- `class` `SearchRequest` at line 19
- `class` `ResultOut` at line 24
- `class` `SearchResponse` at line 31
- `function` `_to_out(r)` at line 38
- `function` `post_search(body)` at line 48

### [app/cli.py](app/cli.py)
- `function` `cli()` at line 14
- `function` `ingest(folder, qdrant_url, qdrant_api_key, gemini_api_key, jina_api_key)` at line 24

### [app/core/config.py](app/core/config.py)
- `class` `Settings` at line 10
- `function` `get_settings()` at line 30

### [app/core/health.py](app/core/health.py)
- `class` `QdrantHealthDependency` at line 12
- `function` `QdrantHealthDependency.from_counts(cls, points_count, documents_count)` at line 19
- `function` `QdrantHealthDependency.counts(self)` at line 22

### [app/core/identity.py](app/core/identity.py)
- `function` `document_id(filename)` at line 8
- `function` `chunk_id(doc_id, chunk_index)` at line 14
- `function` `image_point_id(doc_id, image_ref)` at line 19
- `function` `image_page_from_ref(image_ref)` at line 27

### [app/core/qdrant.py](app/core/qdrant.py)
- `function` `get_qdrant_client(settings)` at line 13
- `function` `ensure_collection(client, name)` at line 18
- `function` `get_collection_stats(client, name)` at line 42

### [app/core/retry.py](app/core/retry.py)
- `class` `TransientError` at line 10
- `function` `with_retries(fn, attempts, base_delay, max_delay)` at line 14

### [app/evaluation/answer_eval.py](app/evaluation/answer_eval.py)
- `function` `parse_citations(answer, n_sources)` at line 26
- `function` `build_judge_prompt(question, answer, sources)` at line 35
- `function` `parse_verdict(raw)` at line 46
- `function` `aggregate(rows)` at line 64
- `function` `rate(key)` at line 69

### [app/evaluation/retrieval_eval.py](app/evaluation/retrieval_eval.py)
- `class` `GoldenCase` at line 12
- `function` `load_golden_set(path)` at line 22
- `function` `source_key(payload)` at line 57
- `function` `case_expected_keys(case)` at line 68
- `function` `rank_case(case, ranked_payloads)` at line 75
- `function` `classify_missing(rows, existing_keys)` at line 90
- `function` `aggregate(rows, k_values)` at line 107

### [app/ingest/caption.py](app/ingest/caption.py)
- `class` `CaptionedImage` at line 29
- `function` `_eligible(img)` at line 35
- `function` `select_captionable(images)` at line 54
- `function` `_mime_type(path)` at line 78
- `function` `_gemini_captioner()` at line 82
- `function` `caption(path, language)` at line 91
- `function` `call()` at line 92
- `function` `caption_images(images, language, captioner)` at line 120

### [app/ingest/chunk.py](app/ingest/chunk.py)
- `function` `detect_language(text)` at line 19
- `class` `Chunk` at line 35
- `function` `chunk_document(parsed, filename, target_tokens, overlap_ratio)` at line 47
- `function` `emit(text, content_type, page, section)` at line 68
- `function` `_is_table(text)` at line 102
- `function` `_is_code_fence(text)` at line 110
- `function` `_emit_table(sec, target_tokens, emit)` at line 115
- `function` `_emit_prose(sec, target_tokens, overlap_ratio, emit)` at line 132

### [app/ingest/embed.py](app/ingest/embed.py)
- `function` `_default_client()` at line 14
- `function` `_embed_batch(client, batch, task_type)` at line 19
- `function` `call()` at line 22
- `function` `embed_documents(texts, client, batch_size)` at line 52
- `function` `embed_query(text, client)` at line 72

### [app/ingest/images.py](app/ingest/images.py)
- `class` `ExtractedImage` at line 13
- `function` `extract_images(path, out_dir, enabled, name_prefix)` at line 18
- `function` `_extract_pdf_images(path, out_dir, prefix)` at line 58
- `function` `_extract_docx_images(path, out_dir, prefix)` at line 78

### [app/ingest/parse.py](app/ingest/parse.py)
- `class` `ParsedSection` at line 11
- `class` `ExtractedImage` at line 19
- `class` `ParsedDocument` at line 25
- `class` `DocumentParseError` at line 31
- `function` `parse_document(path)` at line 35
- `function` `_parse_txt(path)` at line 53
- `function` `_parse_with_docling(path, suffix)` at line 67
- `function` `_split_markdown_sections(markdown)` at line 86
- `function` `flush()` at line 99

### [app/ingest/pipeline.py](app/ingest/pipeline.py)
- `class` `IngestResult` at line 21
- `function` `ingest_file(path, qdrant_client, embedder, collection, filename, images_dir, captioner)` at line 29
- `function` `ingest_paths(paths, qdrant_client, embedder, collection)` at line 96

### [app/ingest/sparse.py](app/ingest/sparse.py)
- `function` `_load_stopwords(name)` at line 31
- `function` `_strip_accents(token)` at line 39
- `function` `tokenize_vi(text)` at line 47
- `function` `add(token)` at line 62
- `function` `tokenize_en(text)` at line 78
- `function` `_term_id(namespace, term)` at line 88
- `function` `_seen_ids()` at line 108
- `function` `_id_owner(probe)` at line 112
- `function` `_register(probe, owner)` at line 116
- `function` `_vectorize(tokens, namespace)` at line 120
- `function` `to_sparse_vector(text, language)` at line 129

### [app/ingest/store.py](app/ingest/store.py)
- `function` `_make_point_struct(chunk, dense, sparse)` at line 14
- `function` `upsert_chunks(client, collection_name, chunks, dense_vectors, sparse_vectors, filename)` at line 38
- `function` `upsert_image_points(client, collection_name, doc_id, images, dense_vectors, sparse_vectors, filename, language)` at line 76
- `function` `delete_document(client, collection_name, doc_id)` at line 120

### [app/main.py](app/main.py)
- `function` `_real_search_fn(qdrant)` at line 26
- `function` `run(query, top_k)` at line 31
- `function` `_real_answer_fn()` at line 43
- `function` `_real_ingest_hook(qdrant)` at line 49
- `function` `run(saved_path, original_name)` at line 52
- `function` `_real_delete_fn(qdrant)` at line 65
- `function` `run(doc_id)` at line 68
- `function` `_real_health_dependency(qdrant)` at line 74
- `class` `_LiveHealth` at line 78
- `function` `_LiveHealth.counts(self)` at line 79
- `function` `create_app(qdrant_health, search_fn, qdrant_delete, images_dir, ingest_hook, upload_dir, max_upload_bytes, answer_fn)` at line 88
- `function` `index()` at line 148

### [app/search/answer.py](app/search/answer.py)
- `class` `AnswerResult` at line 33
- `function` `AnswerResult.__init__(self, answer, sources, model)` at line 36
- `function` `_image_parts(image_results, base)` at line 42
- `function` `generate_answer(query, results, client, images_dir)` at line 62
- `function` `call()` at line 121

### [app/search/hybrid.py](app/search/hybrid.py)
- `class` `SearchResult` at line 14
- `function` `SearchResult.__init__(self, payload, rrf_score, rerank_score, snippet)` at line 17
- `function` `search(query, top_k, qdrant_client, embed_query_fn, translate_fn, rerank_fn)` at line 24

### [app/search/rerank.py](app/search/rerank.py)
- `class` `RerankError` at line 15
- `function` `_default_post()` at line 19
- `function` `post(url, headers, json)` at line 20
- `function` `_post_with_retry(post_fn, headers, body)` at line 26
- `function` `call()` at line 29
- `function` `_rerank_call(query, texts, api_key, post_fn)` at line 49
- `function` `rerank(query, candidates, top_k, post_fn, api_key)` at line 79
- `function` `rerank_hybrid(original_query, translated_query, candidates, top_k, post_fn, api_key)` at line 94

### [app/search/translation.py](app/search/translation.py)
- `function` `translate_query_to_english(query, language, client)` at line 13
- `function` `call()` at line 30

### [scripts/diag_answer.py](scripts/diag_answer.py)
- `class` `R` at line 8

### [scripts/diag_table_answer.py](scripts/diag_table_answer.py)
- `class` `R` at line 11

### [scripts/evaluate_parsing.py](scripts/evaluate_parsing.py)
- `function` `main(argv)` at line 20

### [scripts/evaluation_helpers.py](scripts/evaluation_helpers.py)
- `function` `evaluate_parsing(doc)` at line 17
- `function` `summarize_report(report)` at line 45

### [scripts/measure_answers.py](scripts/measure_answers.py)
- `function` `_excerpt(text, limit)` at line 30
- `function` `_payload_of(result)` at line 35
- `function` `_select_context(results)` at line 41
- `function` `_failed_row(base, message, answer_text)` at line 57
- `function` `run_measurement(cases, search_fn, answer_fn, judge_fn, top_k, delay_seconds)` at line 71
- `function` `format_report(rows, summary, generated_at)` at line 151
- `function` `_production_judge_fn(images_dir)` at line 193
- `function` `judge_fn(question, answer, source_texts, image_results)` at line 206
- `function` `call()` at line 214
- `function` `main()` at line 238

### [scripts/measure_retrieval.py](scripts/measure_retrieval.py)
- `function` `_payload_of(result)` at line 24
- `function` `run_measurement(cases, search_fn, top_k, existing_keys, delay_seconds)` at line 30
- `function` `format_report(rows, summary, generated_at)` at line 73
- `function` `_existing_source_keys(client, collection_name)` at line 114
- `function` `_production_search_fn()` at line 138
- `function` `search_fn(query, top_k)` at line 148
- `function` `main()` at line 160

### [scripts/propose_golden_questions.py](scripts/propose_golden_questions.py)
- `function` `build_prompt(payload)` at line 33
- `function` `_default_client()` at line 41
- `function` `_ask(client, payload)` at line 49
- `function` `call()` at line 50
- `function` `propose_questions(sources, client)` at line 68
- `function` `sample_sources(payloads, limit)` at line 92
- `function` `preferred_first(group)` at line 102
- `function` `_scroll_payloads(client, collection_name, limit)` at line 117
- `function` `to_golden_cases(proposals)` at line 137
- `function` `main()` at line 160

### [tests/api/test_docs.py](tests/api/test_docs.py)
- `class` `FakeQdrantForDelete` at line 13
- `function` `FakeQdrantForDelete.__init__(self)` at line 14
- `function` `FakeQdrantForDelete.__call__(self, doc_id)` at line 17
- `function` `docs_client(clean_env, monkeypatch, tmp_path)` at line 22
- `function` `test_delete_doc_removes_points_and_generated_images(docs_client)` at line 39
- `function` `test_delete_doc_rejects_invalid_uuid(docs_client)` at line 56
- `function` `test_delete_doc_never_touches_path_traversal(docs_client)` at line 63

### [tests/api/test_ingest.py](tests/api/test_ingest.py)
- `class` `FakeIngest` at line 12
- `function` `FakeIngest.__call__(self, saved_path, original_name)` at line 13
- `function` `upload_client(clean_env, monkeypatch, tmp_path)` at line 18
- `function` `test_upload_accepts_supported_files(upload_client)` at line 28
- `function` `test_upload_rejects_unsupported_extension(upload_client)` at line 46
- `function` `test_upload_rejects_oversized_file(upload_client)` at line 58
- `function` `test_upload_sanitizes_filenames(upload_client)` at line 71
- `function` `test_temp_files_cleaned_after_ingest(upload_client)` at line 86
- `function` `test_ingest_hook_runs_off_event_loop(clean_env, monkeypatch, tmp_path)` at line 96
- `function` `hook(path, name)` at line 108
- `async function` `loop_tid()` at line 119
- `function` `test_real_ingest_hook_reports_images_count(clean_env, monkeypatch, tmp_path)` at line 135
- `function` `fake_ingest(path, qdrant_client, **kwargs)` at line 147
- `function` `test_ui_shows_image_count_when_present()` at line 160

### [tests/api/test_search.py](tests/api/test_search.py)
- `class` `FakeHybridSearch` at line 13
- `function` `FakeHybridSearch.__init__(self)` at line 14
- `function` `FakeHybridSearch.__call__(self, query, top_k)` at line 17
- `function` `search_client(clean_env, monkeypatch)` at line 36
- `function` `_fake_answer_fn(query, results)` at line 47
- `function` `test_post_search_returns_results(search_client)` at line 57
- `function` `test_post_search_defaults_top_k_10(search_client)` at line 73
- `function` `test_post_search_requires_query(search_client)` at line 80
- `function` `test_post_search_rejects_invalid_top_k(search_client)` at line 86
- `function` `test_search_provider_error_returns_503(clean_env, monkeypatch)` at line 94
- `function` `failing_search(query, top_k)` at line 100
- `function` `test_search_without_answer_fn_still_returns_results(clean_env, monkeypatch)` at line 110
- `function` `test_answer_generation_failure_is_logged_and_returns_results(clean_env, monkeypatch, caplog)` at line 126
- `function` `failing_answer(query, results)` at line 132

### [tests/conftest.py](tests/conftest.py)
- `function` `clean_env(monkeypatch)` at line 8

### [tests/core/test_qdrant.py](tests/core/test_qdrant.py)
- `function` `test_ensure_collection_creates_dense_and_sparse_config()` at line 11
- `function` `test_ensure_collection_idempotent_when_exists()` at line 30
- `function` `test_get_collection_stats_returns_point_and_doc_counts()` at line 39
- `function` `test_ensure_collection_creates_payload_index_for_doc_id()` at line 58
- `function` `test_ensure_collection_creates_index_even_when_collection_exists()` at line 74
- `function` `test_get_qdrant_client_uses_settings()` at line 85

### [tests/core/test_retry.py](tests/core/test_retry.py)
- `function` `test_retries_transient_then_succeeds()` at line 9
- `function` `flaky()` at line 12
- `function` `test_permanent_error_not_retried()` at line 22
- `function` `broken()` at line 25
- `function` `test_exhausts_attempts()` at line 34
- `function` `always_transient()` at line 37
- `function` `test_backoff_is_bounded()` at line 46
- `function` `always_transient()` at line 49

### [tests/evaluation/test_answer_eval.py](tests/evaluation/test_answer_eval.py)
- `function` `test_parse_citations_finds_in_range_citations()` at line 14
- `function` `test_parse_citations_flags_out_of_range()` at line 20
- `function` `test_parse_citations_flags_missing_citation()` at line 25
- `function` `test_build_judge_prompt_numbers_and_contains_all_parts()` at line 30
- `function` `test_build_judge_prompt_demands_json_and_refusal_is_not_relevant()` at line 40
- `function` `test_parse_verdict_reads_clean_json()` at line 46
- `function` `test_parse_verdict_reads_fenced_json()` at line 55
- `function` `test_parse_verdict_defaults_problem_to_empty_string()` at line 62
- `function` `test_parse_verdict_raises_on_prose_without_json()` at line 67
- `function` `test_parse_verdict_raises_on_missing_boolean()` at line 72
- `function` `_good_row(cid)` at line 77
- `function` `_bad_row(cid)` at line 81
- `function` `test_aggregate_rates_over_judged_rows()` at line 85
- `function` `test_aggregate_excludes_judge_errors_from_rates()` at line 93
- `function` `test_aggregate_counts_answer_errors_as_failures()` at line 101

### [tests/evaluation/test_evaluation_helpers.py](tests/evaluation/test_evaluation_helpers.py)
- `function` `make_doc()` at line 12
- `function` `test_evaluate_parsing_counts_extracts_deterministically()` at line 29
- `function` `test_report_is_deterministic()` at line 41
- `function` `test_summarize_report_emits_markdown_lines()` at line 45

### [tests/evaluation/test_measure_answers.py](tests/evaluation/test_measure_answers.py)
- `class` `_Result` at line 17
- `function` `_Result.__init__(self, payload, snippet)` at line 18
- `function` `_case(cid)` at line 24
- `function` `_fake_search(payloads)` at line 31
- `function` `search(query, top_k, **kwargs)` at line 32
- `function` `_fake_answer(text)` at line 37
- `function` `answer_fn(query, results)` at line 38
- `function` `test_run_measurement_scores_a_fully_correct_case()` at line 43
- `function` `judge(question, answer, source_texts, image_results)` at line 46
- `function` `test_judge_sees_the_full_chunk_text_the_answer_model_saw()` at line 62
- `function` `judge(question, answer, source_texts, image_results)` at line 66
- `function` `test_judge_receives_the_same_image_results_capped_at_three()` at line 76
- `function` `judge(question, answer, source_texts, image_results)` at line 83
- `function` `test_select_context_returns_top_five_full_texts()` at line 93
- `function` `test_answer_failure_counts_as_failed_case_without_judging()` at line 103
- `function` `judge(*args)` at line 106
- `function` `test_search_failure_is_an_error_row_and_does_not_stop_the_run()` at line 121
- `function` `flaky_search(query, top_k, **kwargs)` at line 122
- `function` `test_judge_error_is_excluded_from_rates_and_listed()` at line 137
- `function` `bad_judge(*args)` at line 138
- `function` `test_judge_malformed_json_becomes_a_judge_error()` at line 150
- `function` `test_citation_flags_are_display_only()` at line 159
- `function` `test_no_citation_flag_when_answer_cites_nothing()` at line 170
- `function` `test_run_measurement_paces_requests_with_delay(monkeypatch)` at line 179
- `function` `test_run_measurement_skips_delay_when_unset(monkeypatch)` at line 191
- `function` `test_direct_script_execution_resolves_the_search_wiring(tmp_path)` at line 203
- `function` `test_format_report_renders_aggregate_and_per_case_table()` at line 229

### [tests/evaluation/test_measure_retrieval.py](tests/evaluation/test_measure_retrieval.py)
- `function` `_write_golden_set(path)` at line 11
- `function` `_case(cid, expected_chunk)` at line 21
- `function` `test_run_measurement_ranks_each_case()` at line 29
- `function` `fake_search(query, top_k, **kwargs)` at line 30
- `function` `test_run_measurement_reports_a_miss()` at line 43
- `function` `fake_search(query, top_k, **kwargs)` at line 44
- `function` `test_run_measurement_flags_a_source_absent_from_the_index()` at line 53
- `function` `fake_search(query, top_k, **kwargs)` at line 54
- `function` `test_run_measurement_does_not_flag_an_existing_source_as_missing()` at line 65
- `function` `fake_search(query, top_k, **kwargs)` at line 66
- `function` `test_run_measurement_survives_a_failing_case()` at line 77
- `function` `flaky_search(query, top_k, **kwargs)` at line 78
- `function` `test_run_measurement_paces_requests_with_delay(monkeypatch)` at line 91
- `function` `ok_search(query, top_k, **kwargs)` at line 95
- `function` `test_run_measurement_skips_delay_when_unset(monkeypatch)` at line 107
- `function` `ok_search(query, top_k, **kwargs)` at line 111
- `function` `test_format_report_lists_errored_cases()` at line 119
- `function` `test_format_report_contains_table_and_metrics()` at line 132
- `function` `test_main_wires_providers_and_writes_report(tmp_path, monkeypatch)` at line 144
- `class` `FakeClient` at line 155
- `function` `FakeClient.scroll(self, **kwargs)` at line 156

### [tests/evaluation/test_propose_questions.py](tests/evaluation/test_propose_questions.py)
- `class` `FakeModels` at line 16
- `function` `FakeModels.__init__(self, replies, calls)` at line 17
- `function` `FakeModels.generate_content(self, model, contents, config)` at line 21
- `class` `FakeClient` at line 26
- `function` `FakeClient.__init__(self, replies)` at line 27
- `function` `test_build_prompt_mentions_the_content_and_forbids_naming_the_source()` at line 32
- `function` `test_propose_questions_labels_each_question_with_its_source()` at line 39
- `function` `test_propose_questions_skips_a_failing_source()` at line 61
- `class` `Boom` at line 62
- `class` `models` at line 63
- `function` `Boom.generate_content(**kwargs)` at line 65
- `function` `test_sample_sources_spreads_across_documents()` at line 78
- `function` `test_to_golden_cases_assigns_unique_ids_and_loads(tmp_path)` at line 91

### [tests/evaluation/test_retrieval_eval.py](tests/evaluation/test_retrieval_eval.py)
- `function` `write_cases(path, cases)` at line 18
- `function` `test_load_golden_set_reads_cases(tmp_path)` at line 26
- `function` `test_load_golden_set_skips_blank_lines(tmp_path)` at line 58
- `function` `test_load_golden_set_reports_offending_line(tmp_path)` at line 70
- `function` `test_source_key_distinguishes_text_and_image()` at line 80
- `function` `_case(expected, acceptable)` at line 89
- `function` `test_rank_case_finds_expected_source()` at line 96
- `function` `test_rank_case_accepts_acceptable_source()` at line 109
- `function` `test_rank_case_miss_returns_no_rank()` at line 119
- `function` `test_rank_case_does_not_claim_a_source_is_missing()` at line 129
- `function` `test_aggregate_computes_recall_and_mrr()` at line 138
- `function` `test_aggregate_lists_missing_sources()` at line 153

### [tests/ingest/fixtures_builders.py](tests/ingest/fixtures_builders.py)
- `function` `txt_file(tmp_path)` at line 8
- `function` `pdf_file(tmp_path)` at line 19
- `function` `docx_file(tmp_path)` at line 43
- `function` `corrupt_pdf(tmp_path)` at line 57
- `function` `unsupported_file(tmp_path)` at line 64

### [tests/ingest/test_caption.py](tests/ingest/test_caption.py)
- `function` `make_png(path, width, height, color)` at line 13
- `function` `test_small_images_are_skipped(tmp_path)` at line 22
- `function` `test_tiny_byte_size_is_skipped_even_when_large_px(tmp_path)` at line 31
- `function` `test_identical_images_are_deduplicated(tmp_path)` at line 41
- `function` `test_missing_file_is_skipped_not_raised(tmp_path)` at line 53
- `function` `test_image_cap_is_enforced_in_input_order(tmp_path)` at line 58
- `class` `FakeCaptioner` at line 70
- `function` `FakeCaptioner.__init__(self, replies, fail)` at line 71
- `function` `FakeCaptioner.__call__(self, path, language)` at line 76
- `function` `test_caption_images_returns_captions_in_input_order(tmp_path)` at line 83
- `function` `test_captioning_failure_skips_only_that_image(tmp_path)` at line 99
- `function` `flaky(path, language)` at line 109
- `function` `test_empty_caption_text_is_skipped(tmp_path)` at line 121
- `function` `test_caption_images_with_no_captionable_input_makes_no_provider_call()` at line 131
- `function` `test_oversized_image_is_skipped_not_raised(tmp_path)` at line 139
- `function` `chunk(tag, data)` at line 145
- `function` `test_corrupt_image_file_is_skipped_not_raised(tmp_path)` at line 169

### [tests/ingest/test_chunk.py](tests/ingest/test_chunk.py)
- `function` `make_doc(filename, *texts)` at line 11
- `function` `test_chunks_have_deterministic_ids()` at line 22
- `function` `test_chunks_target_tokens_with_overlap()` at line 34
- `function` `test_table_kept_whole_when_it_fits()` at line 47
- `function` `test_oversized_table_splits_at_row_boundaries()` at line 58
- `function` `test_code_fence_kept_intact()` at line 70
- `function` `test_english_and_vietnamese_language_labels()` at line 80
- `function` `test_image_refs_attach_to_chunks()` at line 94
- `function` `test_chunk_fields_populated()` at line 113

### [tests/ingest/test_embed.py](tests/ingest/test_embed.py)
- `class` `_FakeModels` at line 10
- `function` `_FakeModels.__init__(self, dim, calls, fail_count)` at line 11
- `function` `_FakeModels.embed_content(self, model, contents, config)` at line 16
- `class` `FakeGemini` at line 32
- `function` `FakeGemini.__init__(self, dim, fail_count)` at line 35
- `function` `test_embed_documents_uses_retrieval_document_task_type()` at line 40
- `function` `test_embed_documents_batches_capped_around_100()` at line 49
- `function` `test_embed_documents_validates_response_dimensions()` at line 59
- `function` `test_embed_documents_response_count_must_match()` at line 66
- `function` `test_embed_retries_transient_rate_limit()` at line 73
- `class` `FlakyModels` at line 76
- `function` `FlakyModels.__init__(self)` at line 77
- `function` `FlakyModels.embed_content(self, model, contents, config)` at line 80
- `class` `FlakyClient` at line 95
- `function` `FlakyClient.__init__(self)` at line 96
- `function` `test_embed_does_not_retry_permanent_errors()` at line 105
- `class` `PermanentModels` at line 106
- `function` `PermanentModels.embed_content(self, model, contents, config)` at line 107
- `class` `PermanentClient` at line 110
- `function` `PermanentClient.__init__(self)` at line 111
- `function` `test_embed_query_uses_retrieval_query_task_type()` at line 119

### [tests/ingest/test_images.py](tests/ingest/test_images.py)
- `function` `pdf_with_image(tmp_path)` at line 12
- `function` `test_extract_images_from_pdf(pdf_with_image, tmp_path)` at line 28
- `function` `test_disabled_extraction_returns_empty_list(pdf_with_image, tmp_path)` at line 41
- `function` `test_txt_has_no_images(tmp_path)` at line 46
- `function` `test_extraction_failure_does_not_raise(tmp_path)` at line 53

### [tests/ingest/test_language_detection.py](tests/ingest/test_language_detection.py)
- `function` `test_common_vietnamese_words_detected_as_vi(text)` at line 21
- `function` `test_non_vietnamese_not_detected_as_vi(text)` at line 34
- `function` `test_accentless_query_shares_sparse_terms_with_accented_doc()` at line 38

### [tests/ingest/test_parse.py](tests/ingest/test_parse.py)
- `function` `test_txt_preserves_unicode(txt_file)` at line 18
- `function` `test_pdf_yields_text_and_page_metadata(pdf_file)` at line 30
- `function` `test_docx_yields_text_and_section_metadata(docx_file)` at line 40
- `function` `test_corrupt_pdf_raises_typed_error(corrupt_pdf)` at line 50
- `function` `test_unsupported_extension_raises_typed_error(unsupported_file)` at line 55
- `function` `test_missing_file_raises_typed_error(tmp_path)` at line 60
- `function` `test_splitter_preserves_hash_lines_inside_code_fences()` at line 65

### [tests/ingest/test_pipeline.py](tests/ingest/test_pipeline.py)
- `class` `FakeEmbedder` at line 14
- `function` `FakeEmbedder.__call__(self, texts)` at line 15
- `class` `FakeQdrant` at line 19
- `function` `FakeQdrant.__init__(self)` at line 20
- `function` `FakeQdrant.collection_exists(self, name)` at line 24
- `function` `FakeQdrant.create_collection(self, **kwargs)` at line 27
- `function` `FakeQdrant.create_payload_index(self, collection_name, field_name, field_schema)` at line 30
- `function` `FakeQdrant.upsert(self, collection_name, points)` at line 33
- `function` `FakeQdrant.delete(self, collection_name, points_selector)` at line 36
- `function` `make_chunk(filename, index)` at line 40
- `function` `write_txt(tmp_path, name)` at line 55
- `function` `test_ingest_file_returns_result_with_counts(tmp_path)` at line 61
- `function` `test_same_name_reingest_replaces_old_points(tmp_path)` at line 77
- `function` `test_failure_before_replacement_keeps_old_document(tmp_path)` at line 101
- `class` `ExplodingEmbedder` at line 102
- `function` `ExplodingEmbedder.__call__(self, texts)` at line 103
- `function` `test_ingest_paths_reports_per_file_results(tmp_path)` at line 118
- `function` `test_pipeline_extracts_images_with_doc_id_prefix(tmp_path)` at line 135
- `function` `build_pdf_with_big_image(path)` at line 169
- `function` `test_ingest_captions_images_and_upserts_image_points(tmp_path)` at line 197
- `function` `fake_captioner(path, language)` at line 202
- `function` `test_captioning_failure_still_ingests_text(tmp_path)` at line 223
- `function` `broken_captioner(path, language)` at line 227
- `function` `test_reingest_produces_identical_image_point_ids(tmp_path)` at line 245

### [tests/ingest/test_sparse.py](tests/ingest/test_sparse.py)
- `function` `test_vi_segmentation_keeps_compounds()` at line 9
- `function` `test_en_lowercases_and_preserves_identifiers()` at line 14
- `function` `test_stopword_removal_is_language_specific()` at line 21
- `function` `test_vi_accentless_shares_tokens_with_accented()` at line 29
- `function` `test_unknown_language_uses_en_tokenizer()` at line 39
- `function` `test_empty_input_returns_empty_vector()` at line 46
- `function` `test_sparse_vector_shape_consistent()` at line 52
- `function` `test_same_text_same_vector_deterministic()` at line 60

### [tests/ingest/test_store.py](tests/ingest/test_store.py)
- `function` `make_chunk(filename, index, language)` at line 14
- `function` `test_upsert_chunks_uses_deterministic_point_ids_and_payload()` at line 29
- `function` `test_delete_document_filters_by_doc_id()` at line 54
- `function` `test_upsert_image_points_writes_image_payload()` at line 67
- `class` `FakeClient` at line 76
- `function` `FakeClient.__init__(self)` at line 77
- `function` `FakeClient.upsert(self, collection_name, points)` at line 80
- `function` `test_upsert_image_points_rejects_misaligned_vectors()` at line 112
- `class` `FakeClient` at line 119
- `function` `FakeClient.upsert(self, collection_name, points)` at line 120

### [tests/integration/test_local_smoke.py](tests/integration/test_local_smoke.py)
- `class` `StubSearch` at line 12
- `function` `StubSearch.__init__(self)` at line 15
- `function` `StubSearch.__call__(self, query, top_k)` at line 18
- `class` `StubDelete` at line 37
- `function` `StubDelete.__init__(self, store)` at line 38
- `function` `StubDelete.__call__(self, doc_id)` at line 42
- `class` `StubIngest` at line 47
- `function` `StubIngest.__init__(self, store)` at line 48
- `function` `StubIngest.__call__(self, saved_path, original_name)` at line 51
- `function` `smoke_client(tmp_path)` at line 66
- `function` `test_smoke_ingest_search_delete_health(smoke_client)` at line 78
- `function` `test_server_config_binds_loopback_only()` at line 109

### [tests/search/test_answer.py](tests/search/test_answer.py)
- `class` `_FakeResponse` at line 11
- `function` `_FakeResponse.__init__(self, text)` at line 12
- `class` `_FakeModels` at line 16
- `function` `_FakeModels.__init__(self, reply, calls, fail)` at line 17
- `function` `_FakeModels.generate_content(self, model, contents, config)` at line 22
- `class` `FakeGemini` at line 38
- `function` `FakeGemini.__init__(self, reply, fail)` at line 41
- `function` `FakeGemini.last_parts(self)` at line 46
- `class` `_SearchResult` at line 50
- `function` `_SearchResult.__init__(self, payload, rrf_score, snippet)` at line 51
- `function` `test_generate_answer_uses_context_and_cites_sources()` at line 57
- `function` `test_generate_answer_empty_results()` at line 83
- `function` `test_generate_answer_uses_full_chunk_text_not_truncated_snippet()` at line 93
- `function` `test_generate_answer_logs_provider_failure_and_returns_fallback(caplog)` at line 118
- `function` `test_generate_answer_retries_gemini_503_then_succeeds()` at line 139
- `class` `_FakeAPIError` at line 140
- `function` `_FakeAPIError.__init__(self, code)` at line 141
- `function` `fail_once_then_succeed(**kwargs)` at line 149
- `function` `_image_result(image_ref, caption)` at line 171
- `function` `test_generate_answer_attaches_image_bytes_for_image_results(tmp_path)` at line 179
- `function` `test_missing_image_file_is_skipped_not_fatal(tmp_path)` at line 193
- `function` `test_at_most_three_images_are_attached(tmp_path)` at line 206
- `function` `test_image_ref_cannot_escape_images_dir(tmp_path)` at line 220

### [tests/search/test_hybrid.py](tests/search/test_hybrid.py)
- `class` `FakeQdrant` at line 11
- `function` `FakeQdrant.__init__(self, points)` at line 14
- `function` `FakeQdrant.query_points(self, **kwargs)` at line 18
- `function` `make_payload(lang, text)` at line 40
- `function` `test_search_builds_dense_and_sparse_prefetches_per_variant()` at line 54
- `function` `test_translation_prefetch_uses_en_namespace()` at line 81
- `function` `to_vi_indices(text)` at line 102
- `function` `to_en_indices(text)` at line 108
- `function` `test_search_translates_vietnamese_and_searches_both_variants()` at line 114
- `function` `fake_translate(q, lang)` at line 118
- `function` `test_english_query_gets_vi_accentless_prefetch()` at line 134
- `function` `test_translation_failure_degrades_to_original_query()` at line 153
- `function` `failing_translate(q, lang)` at line 156
- `function` `test_rerank_fn_receives_both_queries_and_language_match()` at line 172
- `function` `fake_rerank(original, translated, docs, top_k)` at line 181
- `function` `test_search_returns_snippets_and_scores()` at line 206

### [tests/search/test_rerank.py](tests/search/test_rerank.py)
- `class` `FakeScoredPoint` at line 9
- `function` `FakeScoredPoint.__init__(self, text, language)` at line 10
- `class` `FakeResponse` at line 15
- `function` `FakeResponse.__init__(self, results, status)` at line 16
- `function` `FakeResponse.raise_for_status(self)` at line 20
- `function` `FakeResponse.json(self)` at line 24
- `function` `test_rerank_sends_api_key_and_model()` at line 28
- `function` `fake_post(url, headers, json)` at line 32
- `function` `test_rerank_caps_candidates_at_50()` at line 49
- `function` `fake_post(url, headers, json)` at line 53
- `function` `test_rerank_retries_transient_then_permanent()` at line 63
- `function` `flaky_post(url, headers, json)` at line 67
- `function` `permanent_post(url, headers, json)` at line 77
- `function` `test_rerank_hybrid_matches_query_to_candidate_language()` at line 84
- `function` `fake_post(url, headers, json)` at line 91
- `function` `test_rerank_hybrid_without_translation_uses_original_for_all()` at line 112
- `function` `fake_post(url, headers, json)` at line 115

### [tests/search/test_translation.py](tests/search/test_translation.py)
- `class` `_FakeModels` at line 7
- `function` `_FakeModels.__init__(self, reply, calls, fail)` at line 8
- `function` `_FakeModels.generate_content(self, model, contents, config)` at line 13
- `class` `FakeTranslator` at line 20
- `function` `FakeTranslator.__init__(self, reply, fail)` at line 23
- `function` `test_vietnamese_query_is_translated()` at line 28
- `function` `test_english_query_skips_translation()` at line 34
- `function` `test_unknown_language_skips_translation()` at line 41
- `function` `test_translation_failure_returns_none()` at line 48
- `function` `test_empty_translation_rejected()` at line 54
- `function` `test_translation_retries_transient_then_succeeds()` at line 60
- `class` `FlakyModels` at line 63
- `function` `FlakyModels.__init__(self)` at line 64
- `function` `FlakyModels.generate_content(self, model, contents, config)` at line 67
- `class` `FlakyTranslator` at line 73
- `function` `FlakyTranslator.__init__(self)` at line 74

### [tests/test_cli.py](tests/test_cli.py)
- `function` `test_cli_ingest_folder_reports_results(tmp_path, monkeypatch)` at line 11
- `class` `FakeEmbedder` at line 18
- `function` `FakeEmbedder.__call__(self, texts)` at line 19
- `class` `FakeQdrant` at line 22
- `function` `FakeQdrant.__init__(self, *a, **kw)` at line 23
- `function` `FakeQdrant.collection_exists(self, name)` at line 26
- `function` `FakeQdrant.create_collection(self, **kwargs)` at line 29
- `function` `FakeQdrant.create_payload_index(self, collection_name, field_name, field_schema)` at line 32
- `function` `FakeQdrant.upsert(self, collection_name, points)` at line 35
- `function` `FakeQdrant.delete(self, collection_name, points_selector)` at line 38

### [tests/test_config.py](tests/test_config.py)
- `function` `test_settings_load_required_keys(clean_env, monkeypatch)` at line 9
- `function` `test_missing_key_raises_clear_error(clean_env, monkeypatch, missing)` at line 28
- `function` `test_get_settings_returns_settings(clean_env, monkeypatch)` at line 46

### [tests/test_health.py](tests/test_health.py)
- `class` `StubQdrantService` at line 8
- `function` `StubQdrantService.__init__(self, points_count, documents_count)` at line 11
- `function` `client(clean_env, monkeypatch)` at line 17
- `function` `test_health_returns_stable_schema(client)` at line 34
- `function` `test_health_reports_zero_counts_initially(clean_env, monkeypatch)` at line 45

### [tests/test_identity.py](tests/test_identity.py)
- `function` `test_document_id_is_deterministic()` at line 9
- `function` `test_document_id_normalizes_filename()` at line 16
- `function` `test_different_filenames_differ()` at line 21
- `function` `test_chunk_id_is_deterministic_and_ordered()` at line 25
- `function` `test_image_point_id_is_deterministic_and_doc_scoped()` at line 34
- `function` `test_image_page_from_ref_reads_pdf_naming_convention()` at line 45

### [tests/test_main_wiring.py](tests/test_main_wiring.py)
- `function` `test_real_search_fn_wires_translation_and_rerank(clean_env, monkeypatch)` at line 12
- `function` `fake_search(query, top_k, qdrant_client, translate_fn, rerank_fn)` at line 23

### [tests/test_web_contract.py](tests/test_web_contract.py)
- `function` `web_client(clean_env, monkeypatch)` at line 15
- `function` `test_static_index_served(web_client)` at line 23
- `function` `test_static_assets_served(web_client)` at line 29
- `function` `test_ui_escapes_untrusted_text()` at line 34
- `function` `test_ui_loads_dompurify()` at line 45
- `function` `test_ui_includes_marked_and_katex()` at line 50
- `function` `test_ui_calls_expected_endpoints()` at line 56
- `function` `test_ui_renders_image_results_from_images_route()` at line 63
- `function` `test_ui_image_source_is_encoded_not_interpolated_raw()` at line 69

## JavaScript/TypeScript Functions

### [web/app.js](web/app.js)
- `arrow` `$` at line 7
- `function` `makeId` at line 33
- `function` `loadChats` at line 37
- `function` `loadSettings` at line 62
- `function` `saveChats` at line 76
- `function` `saveSettings` at line 85
- `function` `createChat` at line 94
- `function` `currentChat` at line 101
- `function` `getChat` at line 105
- `function` `showToast` at line 109
- `function` `updateTheme` at line 116
- `function` `historyGroup` at line 126
- `function` `renderHistory` at line 138
- `function` `renderMarkdown` at line 189
- `function` `addResultDetails` at line 197
- `function` `addSourceChips` at line 229
- `function` `createMessageRow` at line 242
- `function` `renderConversation` at line 283
- `function` `render` at line 311
- `function` `resizeInput` at line 325
- `function` `updateTitle` at line 331
- `function` `addMessage` at line 337
- `function` `readJson` at line 344
- `function` `requestAnswer` at line 359
- `function` `stopGeneration` at line 411
- `function` `submitMessage` at line 425
- `function` `regenerate` at line 440
- `function` `refreshHealth` at line 454
- `function` `uploadFiles` at line 472
- `function` `copyMessage` at line 504
- `function` `closeMobileSidebar` at line 528
