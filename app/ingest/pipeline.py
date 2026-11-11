"""End-to-end ingest orchestration: parse -> images -> chunk -> embed -> store."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from app.core.identity import document_id
from app.core.qdrant import COLLECTION_NAME, ensure_collection
from app.ingest.caption import caption_images
from app.ingest.chunk import chunk_document
from app.ingest.embed import embed_documents
from app.ingest.images import extract_images
from app.ingest.parse import DocumentParseError, parse_document
from app.ingest.sparse import to_sparse_vector
from app.ingest.store import delete_document, upsert_chunks, upsert_image_points

DEFAULT_IMAGES_DIR = Path("data/images")


@dataclass
class IngestResult:
    filename: str
    doc_id: str
    chunks_count: int
    error: str | None
    images_count: int = 0


def ingest_file(
    path: Path,
    qdrant_client,
    embedder=None,
    collection: str = COLLECTION_NAME,
    filename: str | None = None,
    images_dir: Path | None = None,
    captioner=None,
) -> IngestResult:
    """Ingest one file. Same filename replaces the prior document.

    Failure before the delete step (parse/embed) leaves the old document
    untouched; delete happens only after embedding succeeded.

    `filename` overrides the reported/stored name (upload API passes the
    original client name; the saved file is a generated uuid temp name).
    `captioner` injects the image captioner for tests; None uses Gemini Vision.
    """
    filename = filename or path.name
    doc_id = document_id(filename)
    try:
        parsed = parse_document(path)

        # Extract images named after the doc_id so DELETE cleanup can find them.
        effective_images_dir = images_dir or DEFAULT_IMAGES_DIR
        extracted = extract_images(path, out_dir=effective_images_dir, name_prefix=str(doc_id))
        parsed.images = extracted

        chunks = chunk_document(parsed, filename)
        if not chunks and not extracted:
            return IngestResult(filename, str(doc_id), 0, "no content extracted")

        doc_language = chunks[0].language if chunks else "en"
        captioned = caption_images(extracted, doc_language, captioner=captioner)

        texts = [c.text for c in chunks]
        dense = embedder(texts) if embedder is not None else embed_documents(texts)
        sparse = [to_sparse_vector(c.text, c.language) for c in chunks]

        image_dense: list[list[float]] = []
        image_sparse: list = []
        if captioned:
            captions = [c.caption for c in captioned]
            image_dense = embedder(captions) if embedder is not None else embed_documents(captions)
            image_sparse = [to_sparse_vector(cap, doc_language) for cap in captions]

        ensure_collection(qdrant_client, collection)
        delete_document(qdrant_client, collection, doc_id)
        upsert_chunks(qdrant_client, collection, chunks, dense, sparse, filename=filename)
        if captioned:
            upsert_image_points(
                qdrant_client,
                collection,
                doc_id,
                captioned,
                image_dense,
                image_sparse,
                filename=filename,
                language=doc_language,
            )
        return IngestResult(filename, str(doc_id), len(chunks), None, images_count=len(captioned))
    except DocumentParseError as exc:
        return IngestResult(filename, str(doc_id), 0, str(exc))
    except Exception as exc:  # noqa: BLE001
        return IngestResult(filename, str(doc_id), 0, f"ingest failed: {exc}")


def ingest_paths(
    paths: list[Path],
    qdrant_client,
    embedder=None,
    collection: str = COLLECTION_NAME,
) -> list[IngestResult]:
    """Ingest multiple files; per-file failures stay independent."""
    return [
        ingest_file(p, qdrant_client=qdrant_client, embedder=embedder, collection=collection)
        for p in paths
    ]
