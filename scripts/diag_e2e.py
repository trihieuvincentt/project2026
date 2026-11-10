"""End-to-end: the same wiring the app uses, against real providers."""
from app.core.config import get_settings
from app.core.qdrant import get_qdrant_client
from app.search.answer import generate_answer
from app.search.hybrid import search
from app.search.rerank import rerank_hybrid
from app.search.translation import translate_query_to_english

qdrant = get_qdrant_client(get_settings())

query = "tài liệu tham khảo trong đó có table 5-1 không"
results = search(
    query,
    top_k=3,
    qdrant_client=qdrant,
    translate_fn=translate_query_to_english,
    rerank_fn=rerank_hybrid,
)

print("results:", len(results))
for r in results:
    print(f"  rerank={r.rerank_score} rrf={round(r.rrf_score, 4)} has_table={'Table 5-1' in (r.payload.get('text') or '')}")

answer = generate_answer(query, results)
print("\nANSWER:", answer.answer)
print("SOURCES:", [(s["index"], s["filename"]) for s in answer.sources])
