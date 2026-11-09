"""Tests for the ingest CLI."""
from __future__ import annotations

from pathlib import Path

from click.testing import CliRunner

from app.cli import cli


def test_cli_ingest_folder_reports_results(tmp_path: Path, monkeypatch) -> None:
    runner = CliRunner()
    with runner.isolated_filesystem(temp_dir=tmp_path) as td:
        folder = Path(td) / "docs"
        folder.mkdir()
        (folder / "a.txt").write_text("alpha doc", encoding="utf-8")

        # Patch pipeline-level embed + qdrant client construction so no
        # network calls happen during the CLI run.
        from app.ingest import pipeline

        class FakeEmbedder:
            def __call__(self, texts):
                return [[0.1] * 3072 for _ in texts]

        class FakeQdrant:
            def collection_exists(self, name):
                return False

            def create_collection(self, **kwargs):
                pass

            def upsert(self, collection_name, points):
                pass

            def delete(self, collection_name, points_selector):
                pass

        import app.cli as cli_module
        from qdrant_client import QdrantClient

        monkeypatch.setattr(
            cli_module.__name__ and QdrantClient,
            "__new__",
            lambda cls, *a, **kw: FakeQdrant(),
        )
        # Patch embed_documents used inside ingest_file default path
        import app.ingest.pipeline as pl

        monkeypatch.setattr(pl, "embed_documents", FakeEmbedder())

        result = runner.invoke(
            cli,
            [
                "ingest",
                str(folder),
                "--qdrant-url",
                "https://example.qdrant.io:6333",
                "--qdrant-api-key",
                "k",
                "--gemini-api-key",
                "g",
                "--jina-api-key",
                "j",
            ],
            catch_exceptions=False,
        )

    assert result.exit_code == 0
    assert "a.txt" in result.output
