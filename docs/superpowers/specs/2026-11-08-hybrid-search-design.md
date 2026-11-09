# Thiết kế: Hybrid Search cho RAG — Qdrant + RRF + Jina Reranker

**Ngày:** 2026-11-08 · **Trạng thái:** Nháp chờ duyệt · **Quy mô:** Dự án (project)

## 1. Mục đích & lý do

Xây **hệ thống tìm kiếm tài liệu (retrieval) phục vụ RAG** trong `D:\helloworld4` (hiện trống, chưa init git).

- Dữ liệu đầu vào: **PDF, DOCX, TXT**; có thể là **tiếng Việt, tiếng Anh hoặc trộn hai ngôn ngữ**.
- Nội dung gồm: **text, code, bảng biểu, công thức toán (dạng native — không nằm trong ảnh)**, và **ảnh minh họa** đi kèm đoạn văn.
- Người dùng thao tác qua **web UI** (HTML/CSS/JS thuần); về sau pipeline RAG của họ sẽ gọi qua API.
- Hệ thống **chỉ làm retrieval** — không có phần sinh câu trả lời LLM.

Lý do chọn hybrid search: dense search (Gemini embedding) bắt ngữ nghĩa đa ngôn ngữ; BM25 bù chính xác cho từ khóa, mã hiệu, tên riêng và identifier trong code; RRF hợp nhất hai bảng xếp hạng mà không cần chuẩn hóa điểm; reranker (Jina) tinh chỉnh thứ tự cuối cùng. Với câu hỏi tiếng Việt và tài liệu tiếng Anh, hệ thống tìm bằng cả câu gốc lẫn bản dịch tiếng Anh.

## 2. Goals / Non-goals / Anti-goals

**Goals**
- Ingest PDF/DOCX/TXT tiếng Anh hoặc tiếng Việt → chunk → ghi 2 chỉ mục (dense + sparse) vào Qdrant Cloud; mỗi chunk lưu nhãn ngôn ngữ `en`, `vi` hoặc `unknown`.
- Truy vấn hybrid trong 1 lần gọi Query API của Qdrant: dense + sparse prefetch cho câu hỏi gốc và, khi câu hỏi tiếng Việt, cho bản dịch tiếng Anh; hợp nhất RRF phía server; sau đó Jina reranker.
- FastAPI: upload tài liệu, tìm kiếm, xóa tài liệu; web UI hiển thị kết quả kèm điểm, nguồn (file/trang/mục), snippet, bảng markdown, ảnh minh họa gắn với chunk.
- Re-ingest idempotent: ID deterministic, upsert lại không sinh trùng lặp.
- Tìm kiếm tiếng Việt bền với thiếu dấu (`hoa hoc` vẫn khớp `hóa học`) và câu hỏi tiếng Việt có thể truy hồi tài liệu tiếng Anh qua Query Translation.

**Non-goals**
- Không làm phần generation (LLM trả lời) — chỉ retrieval.
- Không OCR trong pipeline core — dữ liệu không có bản scan; công thức/code không nằm trong ảnh. Việc có dùng nhận diện ảnh (OCR/vision) cho **ảnh minh họa** hay không do một spike đánh giá riêng quyết định — xem §11.
- Không OCR ảnh công thức → LaTeX (phase 2, chỉ nếu sau này phát sinh).
- Không xác thực người dùng / multi-tenant.

**Anti-goals (thất bại dù hệ thống chạy được)**
- Bảng/công thức extract vỡ đến mức chunk không dùng được làm ngữ cảnh RAG.
- Truy vấn tiếng Việt không dấu trả kết quả sai hoàn toàn.
- Câu hỏi tiếng Việt không tìm được tài liệu tiếng Anh chỉ vì khác ngôn ngữ.
- Re-ingest làm trùng lặp dữ liệu trong Qdrant.

## 3. Constraints

- Python 3.11+.
- Qdrant **Cloud** — kết nối qua URL + API key (tạo từ web console của Qdrant), **không dùng Docker**.
- Gemini embedding: `gemini-embedding-001`. Jina reranker: `jina-reranker-v3.5` (xác minh đúng model id lúc cài đặt — chỉnh 1 dòng config nếu tên khác).
- API keys qua `.env`: `QDRANT_URL`, `QDRANT_API_KEY`, `GEMINI_API_KEY`, `JINA_API_KEY`.
- Tài liệu không gửi cho bên thứ ba nào ngoài Qdrant / Gemini / Jina.
- UI thuần HTML/CSS/JS, không framework.

## 4. Các hướng đã cân nhắc

### 4.1 PDF parsing — **chọn: Docling làm chính + PyMuPDF trích ảnh**

| Hướng | Kết luận |
|---|---|
| **Docling (chính) + PyMuPDF (trích ảnh minh họa)** | ✅ Bảng tốt nhất trong nhóm open-source, chạy local, miễn phí, xuất markdown có cấu trúc; PyMuPDF trích ảnh nhúng nhanh, có toạ độ trang |
| PyMuPDF một mình | ❌ Bảng vỡ thành dòng rời — vi phạm anti-goal |
| LlamaParse (cloud) | ❌ Chất lượng cao nhưng dữ liệu rời khỏi máy; giữ làm **phương án dự phòng** nếu Docling thất bại trên tài liệu thật |

### 4.2 Sparse vector / BM25 song ngữ — **chọn: tự tính sparse vector**

| Hướng | Kết luận |
|---|---|
| **Tokenizer theo ngôn ngữ + Qdrant IDF modifier** | ✅ Tiếng Việt dùng pyvi, stopword Việt và biến thể bỏ dấu; tiếng Anh dùng tokenizer Unicode-aware và stopword Anh; cùng một pipeline được dùng ở ingest và query |
| FastEmbed `Qdrant/bm25` | ❌ Tokenizer mặc định không phù hợp cho phân đoạn tiếng Việt và xử lý thiếu dấu theo yêu cầu |

Chunk được gắn `language: en | vi | unknown`; ngôn ngữ không chắc chắn không làm mất nội dung, dùng tokenizer dự phòng Unicode-aware. Từ điển term ID phải nhất quán giữa hai ngôn ngữ và ingest/query; namespace term theo ngôn ngữ để tránh va chạm.

### 4.3 Query Translation — **chọn: Gemini dịch câu hỏi tiếng Việt sang tiếng Anh khi cần**

Câu hỏi tiếng Việt được giữ nguyên và dịch thêm sang tiếng Anh; cả hai biến thể đều tham gia tìm kiếm để không bỏ sót tài liệu tiếng Việt, đồng thời truy hồi được tài liệu tiếng Anh. Câu hỏi tiếng Anh không cần dịch. Nếu phát hiện ngôn ngữ không chắc chắn hoặc dịch lỗi/timeout, tiếp tục tìm bằng câu gốc. Gemini chỉ dịch truy vấn, không sinh câu trả lời và không dịch nội dung tài liệu.

Đánh đổi: thêm một lần gọi Gemini và độ trễ/chi phí cho truy vấn tiếng Việt; chấp nhận để tăng recall đa ngôn ngữ. Dùng query gốc khi rerank chunk tiếng Việt và bản dịch khi rerank chunk tiếng Anh.

### 4.4 Hợp nhất kết quả — **chọn: RRF server-side của Qdrant**

Query API 1 lần gọi với 2 prefetch cho truy vấn thường (dense + sparse), hoặc tối đa 4 prefetch (dense + sparse cho câu gốc và bản dịch); hợp nhất bằng `FusionQuery(fusion="rrf")` phía server. Không fuse client-side — đơn giản hơn, là cách chuẩn của Qdrant, và RRF không đòi hỏi chuẩn hóa điểm.

### 4.5 Reranking — **Jina `jina-reranker-v3.5`** (người dùng chỉ định)

Sau RRF: lấy top-50 → gọi Jina rerank → trả top-k cuối (mặc định 10). Chọn query variant cùng ngôn ngữ với từng chunk. Đánh đổi: thêm vài trăm ms độ trễ — chấp nhận được cho RAG.

## 5. Thiết kế chi tiết

### 5.0 Pipeline tổng thể

Hai luồng chính: **ingest** (chạy khi nạp tài liệu) và **truy vấn** (chạy mỗi lần tìm kiếm). Chi tiết từng bước ở §5.1–§5.3.

```
═══════════════════════ INGEST (offline) ═══════════════════════

 file PDF / DOCX / TXT      (upload qua UI, hoặc CLI `ingest`)
        │
        ▼
 ┌──────────────┐   PDF  ──► Docling: layout, sections, bảng, code
 │    PARSE     │   DOCX ──► Docling (công thức OMML → LaTeX)
 └──────────────┘   TXT  ──► đọc trực tiếp
        │
        │        ảnh minh họa: PyMuPDF (PDF) / Docling (DOCX)
        │        └──► data/images/   (bước TÙY CHỌN, không OCR)
        ▼
 ┌──────────────┐   theo cấu trúc: ~700 token, overlap ~10%
 │    CHUNK     │   bảng giữ nguyên khối; ảnh gắn chunk gần nhất
 └──────────────┘
        │
        ├──► DENSE EMBED ──────────┐   ┌── SPARSE (BM25) ◄──┐
        │    Gemini gemini-        │   │ vi: pyvi + stopword│
        │    embedding-001         │   │ + biến thể bỏ dấu │
        │    task_type=RETRIEVAL_  │   │ en: tokenizer     │
        │    DOCUMENT, batch ~100  │   │ Unicode + stopword│
        │    retry/backoff         │   │ (cùng tokenizer   │
        │                          │   │  lúc truy vấn)    │
        ▼                          ▼   ▼                    │
        │              ┌─────────────────────────┐          │
        │              │      QDRANT CLOUD       │          │
        │              │ collection hybrid_docs  │          │
        │              │ dense(3072, COSINE)     │          │
        │              │ sparse(modifier=IDF)    │          │
        │              │ upsert uuid5(doc_id,    │          │
        │              │   chunk_index)          │          │
        │              └─────────────────────────┘          │
        ▼                                                   │
 PAYLOAD mỗi point: doc_id, filename, page,                 │
 section, chunk_index, content_type, language, text, ┌───────┴───────┐
 image_refs[]                                       │ (không vector │
                                                    │  hóa — lưu kèm)
                                                    └───────────────┘

═══════════════════════ QUERY (online) ══════════════════════════

query
        │
        ├──► phát hiện ngôn ngữ
        │       ├── vi → giữ query gốc + Gemini dịch sang en
        │       └── en/unknown → chỉ dùng query gốc
        ├──► mỗi query variant: Gemini embed + sparse tokenizer cùng ngôn ngữ
        ▼
 ┌─────────────────────────────────────────┐
 │ QDRANT QUERY API — 1 lần gọi            │
 │  2 prefetch (dense+sparse) mỗi variant  │
 │  tối đa 4 prefetch → Fusion RRF → top-50│
 └─────────────────────────────────────────┘
        │
        ▼
 ┌─────────────────────────────────────────┐
 │ JINA jina-reranker-v3.5                 │
 │ query cùng ngôn ngữ chunk → top-k (10)  │
 └─────────────────────────────────────────┘
        │
        ▼
 kết quả: payload + điểm rerank + snippet
        │
        ▼
 FastAPI /api/search ──► Web UI (HTML/CSS/JS)
                         · marked: render bảng
                         · KaTeX: render LaTeX
                         · hiện ảnh minh họa (/images/…)
```

### 5.1 Collection Qdrant

```
collection: hybrid_docs
dense:  3072 dims, COSINE                     (gemini-embedding-001)
sparse: SparseVectorParams(index=SparseIndexParams(modifier=IDF))
payload: {
  doc_id, filename, page, section, chunk_index,
  content_type: text | table | code | mixed,
  language: en | vi | unknown,
  text,                                        # nội dung chunk (markdown)
  image_refs: [...]                            # đường dẫn ảnh minh họa gắn chunk
}
```

ID tài liệu `doc_id` = `uuid5(filename)` — upload lại file cùng tên sẽ **thay thế** bản cũ (delete-then-upsert), không sinh trùng. ID chunk = `uuid5(doc_id, chunk_index)` → upsert lại không trùng. Xóa tài liệu = xóa theo filter `doc_id`.

### 5.2 Ingest pipeline

```
file (upload/CLI) → parse
  · PDF/DOCX: Docling → markdown có cấu trúc (sections, bảng, code block)
  · TXT: đọc trực tiếp
  · ảnh minh họa: PyMuPDF trích khỏi PDF, Docling trích khỏi DOCX → data/images/ (bước tùy chọn — bỏ đi không hỏng gì, chỉ là UI không hiện ảnh)
→ chunk theo cấu trúc: ~700 token, overlap ~10%; bảng giữ nguyên khối nếu vừa;
  phát hiện ngôn ngữ cho từng chunk (en/vi/unknown), không loại chunk nếu không chắc;
  ảnh gắn vào chunk gần nhất (theo thứ tự văn bản)
→ dense: Gemini embed (task_type=RETRIEVAL_DOCUMENT, batch ~100 văn bản, retry/backoff)
→ sparse: tokenizer theo ngôn ngữ; vi dùng pyvi + stopword Việt + biến thể bỏ dấu;
  en dùng tokenizer Unicode-aware + stopword Anh
→ upsert Qdrant (payload như 5.1)
```

Công thức: DOCX lưu dạng OMML trong XML → chuyển LaTeX (pandoc/Docling) rồi mới chunk; PDF native giữ dạng text best-effort (giới hạn định dạng, đã bàn). Ảnh minh họa **không OCR** — chỉ trích, lưu file, gắn tham chiếu.

### 5.3 Truy vấn

```
query → phát hiện ngôn ngữ
      → nếu vi: giữ query gốc + Gemini dịch sang tiếng Anh (chỉ dịch query, không sinh câu trả lời)
      → nếu en/unknown hoặc dịch lỗi: dùng query gốc
      → với mỗi query variant: dense embedding (task_type=RETRIEVAL_QUERY)
        + sparse vector bằng tokenizer tương ứng ngôn ngữ
→ Qdrant Query API (một lần gọi): prefetch dense+sparse cho mỗi variant,
  tối đa 4 prefetch → Fusion RRF server-side → top-50
→ Jina rerank: dùng query variant cùng ngôn ngữ với từng chunk
→ top_k (mặc định 10), trả về payload + điểm rerank + snippet
```

Nếu dịch lỗi hoặc timeout, truy vấn gốc vẫn chạy bình thường. Dịch vụ chỉ truyền truy vấn sang Gemini; nội dung tài liệu dịch hoặc sinh câu trả lời không có trong phạm vi.


### 5.4 API (FastAPI)

| Endpoint | Chức năng |
|---|---|
| `POST /api/ingest` | upload 1+n file (multipart) → ingest → trả số chunk |
| `POST /api/search` | `{query, top_k?}` → kết quả có payload, điểm, snippet; câu hỏi tiếng Việt có thể được dịch bổ sung sang tiếng Anh để truy hồi tài liệu tiếng Anh |
| `DELETE /api/docs/{doc_id}` | xóa tài liệu + ảnh liên quan |
| `GET /api/health` | trạng thái collection (số điểm, số tài liệu) |
| `/` | phục vụ `web/` tĩnh; ảnh minh họa tại `/images/...` |

Server bind `127.0.0.1` — **local-only**, không auth. Nếu sau này cần truy cập từ máy khác (ví dụ pipeline RAG chạy ở nơi khác) thì phải thêm auth — việc của một phase riêng.

### 5.5 Web UI (1 trang, HTML/CSS/JS thuần)

```
┌──────────────────────────────────────────────────┐
│  Tìm kiếm tài liệu                    [Ingest ⤴]  │
│  ┌──────────────────────────────────────┐         │
│  │ Nhập truy vấn…                [Tìm]  │         │
│  └──────────────────────────────────────┘         │
│  ── Kết quả (10) ────────────────────────────────│
│  ▸ [0.87] baitap_ch3.pdf · tr.12 · vi · "Ứng dụng" │
│    …snippet với phần khớp được highlight…           │
│    [bảng markdown render bằng marked]               │
│    [ảnh minh họa gắn chunk]                         │
│  ▸ [0.81] english_notes.pdf · p.4 · en · "Application"│
└──────────────────────────────────────────────────┘
```

JS thuần: `fetch` gọi API; **marked** render bảng; **KaTeX** render LaTeX nếu chunk có; nút Ingest hiển thị tiến trình/trạng thái.

### 5.6 Cấu trúc thư mục

```
D:\helloworld4\
├── app/
│   ├── main.py              # FastAPI + mount static
│   ├── core/config.py       # pydantic-settings đọc .env
│   ├── core/qdrant.py       # client + ensure collection
│   ├── ingest/parse.py      # Docling / PyMuPDF / TXT
│   ├── ingest/chunk.py     # chunk + phát hiện language
│   ├── ingest/images.py
│   ├── ingest/embed.py      # Gemini embeddings
│   ├── ingest/sparse.py     # tokenizer en/vi + sparse vector
│   ├── search/translation.py # dịch query vi → en (Gemini)
│   ├── search/hybrid.py    # Query API + RRF
│   ├── search/rerank.py    # Jina
│   ├── api/{ingest,search,docs}.py
│   └── cli.py               # `ingest <folder>`, `search "<query>"`
├── web/{index.html,style.css,app.js}
├── data/{uploads/,images/}
├── tests/
├── .env.example
└── docs/superpowers/specs/  # file này
```

### 5.7 Đánh giá

- **Spike đầu tiên của plan:** chạy Docling trên 1–2 file PDF mẫu thật của người dùng (nhiều công thức, bảng) → xem chất lượng markdown → tinh chỉnh chunking trước khi dựng UI/API. (Người dùng có sẵn tài liệu mẫu, sẽ cung cấp.)
- Bộ ~15 truy vấn đánh giá gồm cả truy vấn tiếng Việt/Anh, có/không dấu, truy vấn tiếng Việt nhắm nội dung tiếng Anh, thuật ngữ, bảng và code; chạy qua CLI đối chiếu dense, sparse, RRF và rerank. Builder soạn bộ ban đầu, người dùng soát và bổ sung truy vấn thật.

## 6. Quyết định người dùng đã chốt

1. Jina `jina-reranker-v3.5` đặt **sau** RRF.
2. Giao diện web: HTML/CSS/JS thuần.
3. Qdrant Cloud (web console), không Docker.
4. Gemini embedding.
5. Không OCR; ảnh trong PDF chỉ là minh họa; công thức/code là native text.
6. Phạm vi dữ liệu: tiếng Anh và tiếng Việt; hỗ trợ text, code, bảng, công thức toán học.
7. Giữ nguyên vector 3072 chiều (quy mô 10–400 trang cho phép).
8. API keys đã có đầy đủ (Qdrant Cloud, Gemini, Jina).
9. Ảnh minh họa: trích hoặc không đều được (tùy chọn); OCR chỉ được dùng nếu pass gate 8/10 — human review chỉ diễn ra **một lần duy nhất lúc test ban đầu**, sau đó hệ thống tự chạy, không cần review nữa; trượt thì bỏ OCR vĩnh viễn (§11).
10. Query Translation: nếu query là tiếng Việt, dùng câu gốc và bản dịch tiếng Anh để tìm; query tiếng Anh không dịch. Nếu dịch lỗi/timeout thì vẫn tìm bằng query gốc. Gemini chỉ dịch query, không sinh câu trả lời.

## 7. Còn lại cho builder (tự quyết, không cần hỏi lại)

- Phiên bản pinned: docling, pymupdf, qdrant-client, google-genai, fastapi, pyvi, uvicorn.
- Chi tiết vocab map cho sparse theo ngôn ngữ (token gốc + biến thể bỏ dấu cho tiếng Việt), danh sách stopword Việt/Anh.
- Heuristic phát hiện ngôn ngữ cho chunk/query; `unknown` dùng tokenizer Unicode-aware và không làm mất nội dung.
- Prompt/dạng response cho Query Translation vi → en; retry/backoff cho translation, Gemini embedding & Jina; xử lý file upload lớn; timeout.
- Kích thước chunk tinh chỉnh sau spike trên tài liệu thật.
- Chọn thư viện gọi Jina (REST trực tiếp hoặc SDK).

## 8. Rủi ro & giới hạn đã biết

- **Công thức PDF native**: text extract luôn ở mức best-effort (giới hạn của định dạng PDF, không phải của công cụ) — chunk vẫn tìm được nhờ chữ xung quanh. DOCX cho LaTeX sạch.
- **Free tier các dịch vụ**: đã xác nhận quy mô **10–400 trang** (~vài trăm đến ~2k chunk, ~25KB/chunk gồm cả HNSW) → dư sức free tier của Qdrant Cloud; **giữ vector 3072 chiều**. Gemini/Jina dùng trong giới hạn quota, có retry/backoff.
- **Đa ngôn ngữ**: bản dịch query có thể không chính xác hoặc làm thay đổi ý nghĩa thuật ngữ; giảm rủi ro bằng cách luôn giữ query gốc, chỉ dịch khi phát hiện tiếng Việt, tìm cả hai variant và rerank theo ngôn ngữ chunk.
- **Sparse tiếng Anh**: tokenizer phải giữ được identifier/code và dấu câu hữu ích; dùng tokenizer Unicode-aware có quy tắc rõ ràng, không áp dụng pyvi cho tiếng Anh.
- **Chi phí/độ trễ Query Translation**: câu hỏi tiếng Việt có thêm một lần gọi Gemini; có timeout/retry hữu hạn và fallback query gốc.

## 9. Các quyết định chốt trong lúc review (builder check, 2026-11-08)

Reviewer độc lập đã đọc bản nháp và nêu 6 câu hỏi; 4 câu tôi tự chốt như sau (người dùng soát khi duyệt):

1. **Re-upload file cùng tên** → thay thế bản cũ (delete-then-upsert theo `doc_id` sinh từ tên file). Không giữ nhiều phiên bản; file khác tên dù cùng nội dung là hai tài liệu riêng.
2. **Chạy local-only**: FastAPI bind `127.0.0.1`, không auth. Mở ra mạng là phase riêng, phải kèm auth.
3. **Ảnh minh họa trong DOCX** cũng được trích và gắn chunk — đối xứng với PDF.
4. **Bộ truy vấn đánh giá**: builder soạn ~15 truy vấn, người dùng soát và bổ sung.

## 10. Đã chốt (2026-11-08)

- API keys: người dùng đã có đầy đủ (Qdrant, Gemini, Jina).
- Quy mô tài liệu: 10–400 trang → giữ 3072 dims, free tier dư sức.
- Tài liệu mẫu cho spike parsing: người dùng sẽ cung cấp.

## 11. Gate OCR cho ảnh minh họa (phase 2, theo yêu cầu người dùng)

Ảnh minh họa là tùy chọn; còn việc **đọc nội dung ảnh** (nhận diện đặc trưng, chữ trong biểu đồ/sơ đồ) chỉ được đưa vào hệ thống nếu qua được bài test sau:

1. Trích ~10 ảnh minh họa thật từ tài liệu của người dùng.
2. Chạy engine nhận diện — đề xuất **Gemini vision** (caption + trích chữ, dùng sẵn `GEMINI_API_KEY`); phương án dự phòng: PaddleOCR / Tesseract.
3. **Human review (một lần duy nhất)**: người dùng soát từng kết quả lúc test ban đầu, đánh giá "đúng đặc trưng" (nhận đúng loại ảnh, nhãn, số liệu chính).
4. **Pass ≥ 8/10** → chốt dùng Gemini vision **vĩnh viễn**: bước nhận diện chạy tự động trong ingest từ đó về sau, **không cần human review nữa**; mô tả ảnh lưu vào payload, trở nên searchable.
   **Fail < 8/10** → bỏ OCR vĩnh viễn khỏi hệ thống; ảnh chỉ được hiển thị bản gốc trong UI.

Kết quả gate được ghi lại trong plan; thất bại không chặn phần còn lại của hệ thống.
