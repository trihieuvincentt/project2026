# Cơ chế chunk và payload trong dự án

Tài liệu này mô tả cách dự án hiện tại đọc, phân loại, chunk và lưu dữ liệu
vào Qdrant. Nó gồm cả dạng chunk đang dùng và dạng payload thực tế.

## Tổng quan luồng xử lý

```text
PDF/DOCX/TXT
  -> parse tài liệu
  -> tách thành section
  -> nhận diện text/table/code/formula/ảnh
  -> chunk theo loại nội dung
  -> tạo dense embedding và sparse embedding
  -> lưu Point vào Qdrant
```

Các bước chính:

1. `TXT` được đọc trực tiếp thành một section.
2. `PDF` và `DOCX` được Docling chuyển thành Markdown.
3. PyMuPDF được dùng làm fallback trích xuất text theo từng trang.
4. Chunker nhận diện bảng, code fence, đoạn văn và công thức.
5. Mỗi chunk nhận một dense vector và sparse vector.
6. Mỗi point trong Qdrant lưu nội dung trong `payload.text`.

Mã xử lý nằm tại:

- [app/ingest/parse.py](../app/ingest/parse.py)
- [app/ingest/chunk.py](../app/ingest/chunk.py)
- [app/ingest/store.py](../app/ingest/store.py)
- [app/ingest/pipeline.py](../app/ingest/pipeline.py)
- [app/ingest/images.py](../app/ingest/images.py)
- [app/ingest/caption.py](../app/ingest/caption.py)

## Payload chung của một chunk

Tất cả chunk văn bản hiện có schema tương tự:

```json
{
  "doc_id": "85914413-5fba-578e-8922-d0ec143c75aa",
  "filename": "Sotaytoanhoc.pdf",
  "chunk_index": 13,
  "page": 3,
  "section": "3. Chỉnh hợp (không lặp)",
  "content_type": "text",
  "language": "vi",
  "text": "Nội dung đầy đủ của chunk...",
  "image_refs": [],
  "topic": null,
  "subtopic": null,
  "formula_latex": null,
  "formula_description": null,
  "conditions": [],
  "symbols": {}
}
```

Ý nghĩa các trường:

| Trường | Ý nghĩa |
|---|---|
| `doc_id` | UUID5 ổn định được tạo từ tên tài liệu. Nạp lại cùng tên sẽ ghi đè tài liệu cũ. |
| `filename` | Tên file gốc do người dùng tải lên. |
| `chunk_index` | Thứ tự chunk trong tài liệu. |
| `page` | Trang nguồn nếu parser cung cấp được. |
| `section` | Tiêu đề hoặc tên section gần chunk đó. |
| `content_type` | Loại chunk: `text`, `markdown`, `table`, `code`, `image` hoặc `formula`. |
| `language` | `vi`, `en` hoặc `unknown`. |
| `text` | Nội dung thực tế dùng để embedding và truyền cho Gemini. |
| `image_refs` | Danh sách ảnh trích xuất gắn vào chunk. |
| `topic` | Chủ đề toán học hoặc chủ đề chung. |
| `subtopic` | Tên khái niệm con. |
| `formula_latex` | Công thức LaTeX chuẩn. |
| `formula_description` | Mô tả công thức. |
| `conditions` | Điều kiện áp dụng công thức. |
| `symbols` | Giải thích từng ký hiệu. |

Mỗi điểm Qdrant còn có hai vector:

```json
{
  "vector": {
    "": [0.1, 0.2, "... dense embedding ..."],
    "sparse": {
      "indices": [12, 90, 301],
      "values": [0.8, 0.6, 0.4]
    }
  }
}
```

Tên sparse vector hiện là `sparse`.

## 1. Chunk văn bản thường

### Cách hoạt động

- Văn bản ≤ 700 từ/word-token được giữ trong một chunk.
- Văn bản dài được chia theo số từ/whitespace token.
- Mặc định mỗi chunk mục tiêu khoảng 700 token.
- Hai chunk liên tiếp có overlap 10%, tương ứng khoảng 70 token.
- Tiếp tục chia cho đến hết text.

Ví dụ một section:

```text
Một hoán vị của n phần tử là một dãy có thứ tự của n phần tử đó,
mỗi phần tử có mặt trong dãy đúng một lần.
```

Payload:

```json
{
  "doc_id": "a2b1c3d4-...",
  "filename": "Sotaytoanhoc.pdf",
  "chunk_index": 2,
  "page": null,
  "section": "1. Hoán vị (không lặp)",
  "content_type": "markdown",
  "language": "vi",
  "text": "Một hoán vị của n phần tử là một dãy có thứ tự của n phần tử đó, mỗi phần tử có mặt trong dãy đúng một lần.",
  "image_refs": [],
  "topic": null,
  "subtopic": null,
  "formula_latex": null,
  "formula_description": null,
  "conditions": [],
  "symbols": {}
}
```

`page` có thể là `null` cho nội dung lấy trực tiếp từ export Markdown của
Docling. Khi dùng fallback PyMuPDF theo trang, `page` có giá trị số trang.

## 2. Chunk bảng

### Cách hoạt động

- Dòng Markdown bắt đầu bằng `|` được nhận diện là bảng.
- Nếu bảng đủ nhỏ, toàn bộ bảng được giữ trong một chunk.
- Nếu bảng dài hơn `target_tokens`, bảng được chia tại ranh giới hàng.
- Không cắt một hàng bảng làm đôi.
- `content_type` của chunk là `table`.
- `text` vẫn là Markdown của bảng, chưa chuyển thành JSON hàng/cột riêng.

Ví dụ bảng đầu vào:

```markdown
| Khái niệm | Công thức |
|---|---|
| Chỉnh hợp không lặp | A_n^k = n!/(n-k)! |
| Chỉnh hợp lặp | A_n^k = n^k |
```

Payload:

```json
{
  "doc_id": "b1234567-...",
  "filename": "bang-cong-thuc.pdf",
  "chunk_index": 7,
  "page": 4,
  "section": "Bảng công thức",
  "content_type": "table",
  "language": "vi",
  "text": "| Khái niệm | Công thức |\n|---|---|\n| Chỉnh hợp không lặp | A_n^k = n!/(n-k)! |\n| Chỉnh hợp lặp | A_n^k = n^k |",
  "image_refs": [],
  "topic": null,
  "subtopic": null,
  "formula_latex": null,
  "formula_description": null,
  "conditions": [],
  "symbols": {}
}
```

Nếu bảng dài hơn giới hạn:

```json
{
  "chunk_index": 7,
  "content_type": "table",
  "text": "| Tên | Giá trị |\n|---|---|\n| A | 10 |\n| B | 20 |"
}
```

```json
{
  "chunk_index": 8,
  "content_type": "table",
  "text": "| Tên | Giá trị |\n|---|---|\n| C | 30 |\n| D | 40 |"
}
```

### Trạng thái hiện tại

Payload hiện chưa có:

```json
{
  "headers": ["Khái niệm", "Công thức"],
  "rows": [
    ["Chỉnh hợp không lặp", "A_n^k = n!/(n-k)!"]
  ]
}
```

Đây là phần cần được nâng cấp nếu ứng dụng muốn truy vấn bảng theo ô/cột
chính xác thay vì chỉ embedding toàn bộ text Markdown.

## 3. Chunk code

### Cách hoạt động

- Text bắt đầu và kết thúc bằng ba dấu backtick được nhận diện là code fence.
- Code block được giữ nguyên trong một chunk.
- Không chia code block để tránh làm gãy cú pháp.
- `content_type` là `code`.

Ví dụ:

````markdown
```python
def factorial(n):
    result = 1
    for i in range(2, n + 1):
        result *= i
    return result
```
````

Payload:

```json
{
  "doc_id": "c9876543-...",
  "filename": "lap-trinh.pdf",
  "chunk_index": 3,
  "page": 2,
  "section": "Ví dụ code",
  "content_type": "code",
  "language": "en",
  "text": "```python\ndef factorial(n):\n    result = 1\n    for i in range(2, n + 1):\n        result *= i\n    return result\n```",
  "image_refs": [],
  "topic": null,
  "subtopic": null,
  "formula_latex": null,
  "formula_description": null,
  "conditions": [],
  "symbols": {}
}
```

Khi một file là `TXT`, `content_type` ban đầu là `text`, không phải `markdown`.

## 4. Chunk công thức toán

### Cách hoạt động hiện tại

Khi Docling phát hiện placeholder công thức:

```text
<!-- formula-not-decoded -->
```

dự án thực hiện:

1. Dùng Docling export Markdown để lấy text xung quanh công thức.
2. Dùng PyMuPDF đọc text theo từng trang làm fallback.
3. Tạo `FormulaRecord` cho công thức đã biết trong PDF.
4. Nối công thức LaTeX và metadata vào chunk tương ứng.
5. Thay placeholder trong chunk bằng công thức có wrapper:

```text
$$A_n^k = \frac{n!}{(n-k)!}$$
```

6. Lưu công thức và metadata vào cả `text` lẫn payload riêng.

Ví dụ công thức chỉnh hợp không lặp:

```json
{
  "doc_id": "85914413-5fba-578e-8922-d0ec143c75aa",
  "filename": "Sotaytoanhoc.pdf",
  "chunk_index": 13,
  "page": 3,
  "section": "PDF text fallback",
  "content_type": "text",
  "language": "vi",
  "text": "Cho n phần tử khác nhau, k <= n.\n\nSố chỉnh hợp chập k được tính theo công thức:\n\n$$A_n^k = \\frac{n!}{(n-k)!}$$\n\nChủ đề: Chỉnh hợp\nKhái niệm: Chỉnh hợp không lặp\nLoại nội dung: definition_and_formula\nCông thức LaTeX: $A_n^k = \\frac{n!}{(n-k)!}$\nMô tả công thức: Công thức tính số chỉnh hợp chập k của n phần tử\nĐiều kiện: k <= n; n, k là số nguyên không âm\nKý hiệu: A_n^k: Số chỉnh hợp chập k của n phần tử; n: Số phần tử đã cho; k: Số phần tử được chọn\nTrang nguồn: 3",
  "topic": "Chỉnh hợp",
  "subtopic": "Chỉnh hợp không lặp",
  "formula_latex": "A_n^k = \\frac{n!}{(n-k)!}",
  "formula_description": "Công thức tính số chỉnh hợp chập k của n phần tử",
  "conditions": [
    "k <= n",
    "n, k là số nguyên không âm"
  ],
  "symbols": {
    "A_n^k": "Số chỉnh hợp chập k của n phần tử",
    "n": "Số phần tử đã cho",
    "k": "Số phần tử được chọn"
  }
}
```

Ví dụ công thức chỉnh hợp lặp:

```json
{
  "topic": "Chỉnh hợp",
  "subtopic": "Chỉnh hợp lặp",
  "content_type": "definition_and_formula",
  "formula_latex": "\\overline{A}_n^k = n^k",
  "formula_description": "Công thức tính số chỉnh hợp lặp chập k của n phần tử",
  "conditions": [
    "k là số tự nhiên",
    "n là số nguyên dương"
  ],
  "symbols": {
    "A_n^k": "Số chỉnh hợp lặp chập k",
    "n": "Số phần tử có thể chọn",
    "k": "Độ dài dãy"
  },
  "page": 4
}
```

### Chunk công thức nên có tối thiểu

Một chunk công thức lý tưởng nên tự chứa:

1. Tên khái niệm.
2. Định nghĩa.
3. Công thức LaTeX.
4. Điều kiện áp dụng.
5. Giải thích ký hiệu.
6. Trang nguồn.
7. Nội dung gốc gần công thức.

Ví dụ text cuối cùng:

```text
Chủ đề: Chỉnh hợp
Khái niệm: Chỉnh hợp không lặp
Định nghĩa: Một chỉnh hợp chập k của n phần tử là một dãy có thứ tự gồm k phần tử
được chọn từ n phần tử đã cho, mỗi phần tử xuất hiện không quá một lần.
Công thức: $$A_n^k = n(n-1)...(n-k+1) = \frac{n!}{(n-k)!}$$
Điều kiện: k <= n
Ký hiệu:
- A_n^k: số chỉnh hợp chập k của n phần tử
- n: số phần tử đã cho
- k: số phần tử được chọn
Trang: 3
```

## 5. Chunk fallback PDF theo trang

Nếu Docling xuất placeholder công thức, dự án bổ sung thêm các chunk text
được trích bởi PyMuPDF. Mỗi section fallback có:

```json
{
  "page": 3,
  "section": "PDF text fallback",
  "content_type": "text",
  "language": "vi",
  "text": "Toàn bộ text selectable gần trang 3..."
}
```

Ưu điểm:

- Giữ được nội dung chữ có thể đọc trong trang.
- Giữ được trang nguồn.
- Có thể lấy công thức đã biết và bổ sung metadata.

Hạn chế:

- Công thức vẫn có thể bị trích thành glyph riêng hoặc biểu thức rời rạc.
- Một chunk fallback có thể chứa nhiều chủ đề trên cùng trang.
- Công thức chưa được OCR/vision thành LaTeX tự động cho mọi công thức mới.
- Catalog công thức trong code hiện là danh sách theo PDF mẫu, không phải parser
  LaTeX tổng quát.

## 6. Chunk ảnh

### Cách trích xuất

- PDF: PyMuPDF lấy ảnh nhúng theo trang.
- DOCX: ZIP API đọc `word/media/*`.
- Pillow kiểm tra kích thước và khả năng decode.
- Gemini Vision tạo caption cho ảnh đủ điều kiện.
- Ảnh trùng được loại bằng SHA-256.
- Số ảnh tối đa cho một tài liệu là 40.

Điều kiện chọn ảnh:

- Dung lượng ≥ 5.000 byte.
- Kích thước tối thiểu 100 × 100 px.
- Không trùng ảnh đã chọn.

Payload điểm ảnh:

```json
{
  "doc_id": "85914413-5fba-578e-8922-d0ec143c75aa",
  "filename": "Sotaytoanhoc.pdf",
  "chunk_index": -1,
  "page": 10,
  "section": null,
  "content_type": "image",
  "language": "vi",
  "text": "Hình minh họa biểu diễn mặt phẳng tọa độ với trục x và trục y.",
  "image_refs": [],
  "image_ref": "85914413-5fba-578e-8922-d0ec143c75aa_p10_i0.png",
  "caption": "Hình minh họa biểu diễn mặt phẳng tọa độ với trục x và trục y."
}
```

Ảnh không dùng `chunk_index` thông thường mà dùng `-1`. Point ảnh được embed
theo `caption`, không embed trực tiếp ảnh trong pipeline Python hiện tại.

## 7. Chunk ID và ghi đè tài liệu

Chunk ID được tạo deterministic:

```text
doc_id = UUID5("doc:" + filename.lower().strip())
chunk_id = UUID5("chunk:" + doc_id + ":" + chunk_index)
```

Ví dụ:

```text
Tên file: Sotaytoanhoc.pdf
doc_id: ổn định theo tên file
chunk 0: UUID5(doc_id, 0)
chunk 1: UUID5(doc_id, 1)
```

Khi nạp lại cùng tên:

1. Tính lại cùng `doc_id`.
2. Xóa toàn bộ point có `doc_id` trùng.
3. Nạp chunk mới.
4. Thêm/chỉnh sửa ảnh caption tương ứng.

## 8. Chunk overlap

Mặc định:

```python
target_tokens = 700
overlap_ratio = 0.10
overlap = 70
step = 630
```

Ví dụ text 1.400 từ:

```text
Chunk 1: từ 1 đến 700
Chunk 2: từ 631 đến 1.330
Chunk 3: từ 1.261 đến 1.400
```

Overlap giúp câu hỏi gần ranh giới chunk vẫn tìm được ngữ cảnh, nhưng chunk
bảng và code không dùng cơ chế overlap; bảng được chia theo hàng và code được
giữ nguyên.

## 9. Embed và truy xuất

Mỗi chunk text được embed bằng:

- Dense embedding: Gemini embedding.
- Sparse embedding: tokenizer/TF-like sparse vector của dự án.

Pipeline truy xuất:

```text
Dense search
  + sparse search
  -> RRF fusion
  -> reranking
  -> top-k context
  -> Gemini answer
```

Chunk công thức nên có cả text tiếng Việt và LaTeX trong `text` để hỗ trợ:

- truy vấn theo tên công thức;
- truy vấn theo ký hiệu;
- truy vấn theo điều kiện;
- truy vấn theo mô tả công thức.

Ví dụ truy vấn và payload phù hợp:

```text
Câu hỏi: Công thức chỉnh hợp không lặp là gì?
Truy vấn: chỉnh hợp không lặp công thức n k giai thừa
Payload:
  topic = Chỉnh hợp
  subtopic = Chỉnh hợp không lặp
  formula_latex = A_n^k = n!/(n-k)!
  conditions = k <= n
```

## 10. Kết luận

Hiện dự án có:

| Loại | `content_type` | Cách chunk |
|---|---|---|
| Văn bản thường | `text`/`markdown` | Cắt theo word và overlap |
| Bảng | `table` | Giữ nguyên hoặc chia theo hàng |
| Code | `code` | Giữ nguyên code fence |
| Công thức | `text` có metadata công thức | Ghép công thức và metadata vào chunk section/trang |
| Ảnh | `image` | Caption thành chunk riêng |
| Fallback PDF | `text` | Một chunk theo trang |

Để đạt chunk công thức hoàn chỉnh hơn trong tương lai, nên thêm một chunk
độc lập cho từng công thức thay vì ghép công thức vào một chunk nội dung dài.
