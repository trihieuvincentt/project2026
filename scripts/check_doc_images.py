"""Check image points and extracted images for one document."""
import sys

from app.core.config import get_settings
from app.core.identity import document_id
from app.core.qdrant import COLLECTION_NAME, get_qdrant_client

name = sys.argv[1] if len(sys.argv) > 1 else "Practical Natural Language Processing.pdf"
doc_id = str(document_id(name))
print("doc_id:", doc_id)

client = get_qdrant_client(get_settings())
points, _ = client.scroll(collection_name=COLLECTION_NAME, limit=1000, with_payload=True)

doc_points = [p for p in points if p.payload.get("doc_id") == doc_id]
print(f"points for this doc: {len(doc_points)}")
image_points = [p for p in doc_points if p.payload.get("content_type") == "image"]
print(f"image points: {len(image_points)}")
for p in image_points:
    pl = p.payload
    print(f"  ref={pl.get('image_ref')} page={pl.get('page')}")
    print(f"  caption={pl.get('caption', '')[:150]}")

placeholders = [p for p in doc_points if "<!-- image -->" in (p.payload.get("text") or "")]
print(f"text chunks containing '<!-- image -->': {len(placeholders)}")
