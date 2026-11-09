"""CLI entry point for the Hybrid Search RAG pipeline."""
from __future__ import annotations

from pathlib import Path

import click

from app.ingest.pipeline import ingest_paths

SUPPORTED_SUFFIXES = {".txt", ".pdf", ".docx"}


@click.group()
def cli() -> None:
    """Hybrid Search RAG CLI."""


@cli.command()
@click.argument("folder", type=click.Path(exists=True, file_okay=False, path_type=Path))
@click.option("--qdrant-url", required=True, envvar="QDRANT_URL")
@click.option("--qdrant-api-key", required=True, envvar="QDRANT_API_KEY")
@click.option("--gemini-api-key", required=True, envvar="GEMINI_API_KEY")
@click.option("--jina-api-key", required=True, envvar="JINA_API_KEY")
def ingest(folder: Path, qdrant_url: str, qdrant_api_key: str, gemini_api_key: str, jina_api_key: str) -> None:
    """Ingest all supported files from FOLDER into Qdrant Cloud."""
    from app.core.config import Settings
    from app.core.qdrant import COLLECTION_NAME, ensure_collection
    from qdrant_client import QdrantClient

    settings = Settings(
        qdrant_url=qdrant_url,
        qdrant_api_key=qdrant_api_key,
        gemini_api_key=gemini_api_key,
        jina_api_key=jina_api_key,
    )
    qdrant = QdrantClient(url=settings.qdrant_url, api_key=settings.qdrant_api_key)
    ensure_collection(qdrant, name=COLLECTION_NAME)

    files = sorted(p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in SUPPORTED_SUFFIXES)
    if not files:
        click.echo("No supported files (.txt/.pdf/.docx) found in folder.")
        return

    results = ingest_paths(files, qdrant_client=qdrant)

    successes, errors = [], []
    for r in results:
        if r.error is None and r.chunks_count > 0:
            successes.append(f"{r.filename} ({r.chunks_count} chunks)")
        else:
            errors.append((r.filename, r.error or "no content"))

    for s in successes:
        click.echo(f"Ingested: {s}")
    for filename, err in errors:
        click.echo(f"Error: {filename}: {err}", err=True)
    click.echo(f"Done: {len(successes)} ok, {len(errors)} failed.")


if __name__ == "__main__":
    cli()
