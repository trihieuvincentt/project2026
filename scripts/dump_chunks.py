"""Dump every chunk in the Qdrant collection to inspect what was actually indexed.

Usage: python scripts/dump_chunks.py [substring-filter]
"""
import sys

from app.core.config import get_settings
from app.core.qdrant import COLLECTION_NAME, get_qdrant_client

needle = sys.argv[1].lower() if len(sys.argv) > 1 else None

client = get_qdrant_client(get_settings())

points, _ = client.scroll(
    collection_name=COLLECTION_NAME,
    limit=1000,
    with_payload=True,
)

print(f"total chunks: {len(points)}")
print("-" * 100)
for p in sorted(points, key=lambda x: (x.payload.get("filename", ""), x.payload.get("chunk_index", 0))):
    pl = p.payload
    text = pl.get("text", "") or ""
    if needle and needle not in text.lower():
        continue
    print(
        f"[{pl.get('chunk_index')}] page={pl.get('page')} type={pl.get('content_type')} "
        f"lang={pl.get('language')} section={pl.get('section')!r} chars={len(text)}"
    )
    print(f"    {text[:400].replace(chr(10), ' | ')}")
    print()
