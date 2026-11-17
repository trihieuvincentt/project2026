"""Reproduce the user's query and show where image points rank."""
from app.core.config import get_settings
from app.core.qdrant import get_qdrant_client
from app.search.answer import generate_answer
from app.search.hybrid import search
from app.search.rerank import rerank_hybrid
from app.search.translation import translate_query_to_english

qdrant = get_qdrant_client(get_settings())
query = "Hình 1-1 thể hiện mối quan hệ giữa các nhiệm vụ NLP và những ứng dụng thực tế như thế nào?"

for top_k in (3, 10):
    results = search(
        query,
        top_k=top_k,
        qdrant_client=qdrant,
        translate_fn=translate_query_to_english,
        rerank_fn=rerank_hybrid,
    )
    print(f"=== top_k={top_k} ===")
    for i, r in enumerate(results):
        ct = (r.payload or {}).get("content_type")
        ref = (r.payload or {}).get("image_ref", "")
        rr = round(r.rerank_score, 3) if r.rerank_score is not None else None
        print(f"  [{i+1}] type={ct} rerank={rr} rrf={round(r.rrf_score,3)} ref={ref or (r.payload.get('text','')[:60])}")
    if top_k == 10:
        answer = generate_answer(query, results)
        print("\nANSWER:", answer.answer[:600])
