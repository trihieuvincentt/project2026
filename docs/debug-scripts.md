# Script chẩn đoán (Diagnostic Scripts)

Tài liệu này giải thích hai script chẩn đoán trong thư mục `scripts/`, dành
cho người dùng/members muốn hiểu hoặc gỡ lỗi **phần hình ảnh** của hệ thống
hybrid search.

Cả hai script đều **chỉ đọc**: chúng chỉ scroll dữ liệu từ Qdrant Cloud để
in ra màn hình, không ghi đè, không tạo điểm mới, không tốn quota embedding
hay rerank. Chạy bằng interpreter của project:

```powershell
.venv\Scripts\python.exe scripts\<tên-script>.py <tham-số>
```

Yêu cầu file `.env` đã có `QDRANT_URL` và `QDRANT_API_KEY` (script thứ hai
cần thêm `GEMINI_API_KEY` và `JINA_API_KEY`).

---

## `check_doc_images.py` — kiểm tra ảnh đã index của một tài liệu

**Tác dụng:** trả lời câu hỏi *"với tài liệu X, index đang có những gì?"*.
Script scroll toàn bộ điểm của một tài liệu rồi in ra:

- `doc_id` của tài liệu (tính từ tên file bằng cùng hàm băm mà hệ thống dùng
  khi ingest — nên kết quả luôn khớp với index thật)
- Tổng số điểm (chunk text + ảnh) của tài liệu đó
- Danh sách **image points**: `image_ref`, trang PDF, và caption do Gemini
  Vision sinh ra (cắt 150 ký tự)
- Số chunk text đang chứa placeholder `<!-- image -->` (chỗ mà ảnh được
  "neo" vào trong text khi hiển thị kết quả tìm kiếm)

**Khi nào dùng:**

- Sau khi ingest xong, muốn xác nhận ảnh đã được trích xuất và caption
- Sau khi **đổi caption prompt**, muốn xem nhanh caption mới trước khi chạy
  lại `scripts/measure_retrieval.py`
- Khi ảnh không hiện trong kết quả tìm kiếm — kiểm tra xem ảnh có nằm
  trong index không, caption có rỗng/lệch không

**Cách chạy** (không tham số = mặc định `Practical Natural Language
Processing.pdf`; truyền tên file khác để kiểm tra tài liệu khác):

```powershell
.venv\Scripts\python.exe scripts\check_doc_images.py
.venv\Scripts\python.exe scripts\check_doc_images.py "Designing Large Language Model Applications.pdf"
```

**Ví dụ đầu ra:**

```text
doc_id: 6a4b3fa3-4d2c-594c-a10a-7d6054766a54
points for this doc: 31
image points: 10
  ref=6a4b3fa3-..._p1_i0.png page=2
  caption=This diagram categorizes natural language processing topics into
  three color-coded horizontal rows labeled "Core Tasks" ...
  ref=6a4b3fa3-..._p12_i0.png page=13
  caption=This Euler diagram illustrates the structural relationships among
  Artificial intelligence (AI), Machine learning (ML) ...
text chunks containing '<!-- image -->': 10
```

Đọc kết quả: `image points` phải bằng số ảnh thực có trong PDF; mỗi ảnh có
caption mô tả nội dung là caption tốt. Placeholder count bằng image points
cho biết mỗi ảnh đều được neo vào một chunk text.

---

## `diag_fig11.py` — tái hiện sự cố "Hình 1-1" (kỷ yếu)

**Tác dụng:** tái hiện **sự cố gốc** đã dẫn đến việc xây dựng bộ golden set:
khi người dùng hỏi *"Hình 1-1 thể hiện mối quan hệ giữa các nhiệm vụ NLP và
những ứng dụng thực tế như thế nào?"* với `top_k=3` (giá trị cũ của UI),
điểm ảnh chứa đúng Hình 1-1 **không lọt vào kết quả** dù hybrid search vẫn
tìm thấy nó ở top 10. Script chạy lại đúng câu hỏi đó, in bảng xếp hạng của
từng kết quả (kèm `rerank_score` và `rrf_score`) ở cả `top_k=3` lẫn
`top_k=10`, rồi in câu trả lời mà hệ thống sinh ra.

**Khi nào dùng:**

- **Hồ sơ tham khảo** — hiểu bối cảnh ra đời của golden set và
  `scripts/measure_retrieval.py` (xem
  `docs/superpowers/specs/2026-11-11-golden-set-design.md`)
- Muốn quan sát thủ công cách pipeline dịch → hybrid → rerank xếp hạng cho
  MỘT câu hỏi cụ thể (sửa biến `query` trong file để thử câu khác)

**Lưu ý:** câu hỏi "Hình 1-1" hiện đã được đo tự động bởi golden set
(case `c04` trong `data/golden_set.jsonl`, hiện hit rank 1) — script này
không còn là công cụ kiểm thử chính, chỉ giữ lại làm tư liệu.

**Cách chạy** (tốn quota Gemini + Jina cho 2 lần search và 1 lần sinh câu
trả lời):

```powershell
.venv\Scripts\python.exe scripts\diag_fig11.py
```

**Ví dụ đầu ra:**

```text
=== top_k=3 ===
  [1] type=markdown rerank=0.912 rrf=0.833 ref=...  (chunk text)
  [2] type=markdown rerank=0.874 rrf=0.778 ref=...
  [3] type=markdown rerank=0.861 rrf=0.765 ref=...
=== top_k=10 ===
  ...
  [8] type=image rerank=0.845 rrf=0.702 ref=..._p1_i0.png   <- Hình 1-1
ANSWER: ...
```

Đọc kết quả: nếu image point chỉ xuất hiện khi `top_k=10` mà vắng ở
`top_k=3`, đó chính là dạng lỗi đã từng xảy ra — và giờ được golden set
đo lại tự động sau mỗi thay đổi.

---

## Xem thêm

- Đo chất lượng retrieval: `scripts/measure_retrieval.py` (xem
  `docs/superpowers/evaluations/2026-11-17-retrieval-baseline.md` cho
  baseline hiện tại: recall@5 = 1.000, MRR = 1.000 trên 27 case)
- Sinh câu hỏi ứng viên cho golden set: `scripts/propose_golden_questions.py`
- Các script `diag_*.py` khác trong `scripts/` phục vụ gỡ lỗi từng tầng
  riêng lẻ (answer, embedding models, parsing, Gemini raw)
