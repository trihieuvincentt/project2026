"""Print the full text of one chunk by index. Usage: python scripts/show_chunk.py <index>"""
import sys

from app.core.config import get_settings
from app.core.qdrant import COLLECTION_NAME, get_qdrant_client

want = int(sys.argv[1])
client = get_qdrant_client(get_settings())
points, _ = client.scroll(collection_name=COLLECTION_NAME, limit=1000, with_payload=True)

for p in points:
    pl = p.payload
    if pl.get("chunk_index") == want:
        print(f"filename={pl.get('filename')} page={pl.get('page')} type={pl.get('content_type')}")
        print(f"section={pl.get('section')!r} chars={len(pl.get('text', ''))}")
        print(f"image_refs={pl.get('image_refs')}")
        print("=" * 100)
        print(pl.get("text", ""))
        break
else:
    print("chunk not found")
