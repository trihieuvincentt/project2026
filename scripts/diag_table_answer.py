"""End-to-end check: generate_answer with the real chunk that holds Table 5-1."""
from app.core.config import get_settings
from app.core.qdrant import COLLECTION_NAME, get_qdrant_client
from app.search.answer import generate_answer

client = get_qdrant_client(get_settings())
points, _ = client.scroll(collection_name=COLLECTION_NAME, limit=1000, with_payload=True)
chunk2 = next(p for p in points if p.payload.get("chunk_index") == 2)


class R:
    payload = chunk2.payload
    rrf_score = 0.9
    snippet = (chunk2.payload.get("text") or "")[:200]


result = generate_answer("Tài liệu tham khảo trong đó có table 5-1 không?", [R()])
print("ANSWER:", result.answer)
