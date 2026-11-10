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

        class FakeEmbedder:
            def __call__(self, texts):
                return [[0.1] * 3072 for _ in texts]

        class FakeQdrant:
            def __init__(self, *a, **kw) -> None:
                pass

            def collection_exists(self, name):
                return False

            def create_collection(self, **kwargs):
                pass

            def create_payload_index(self, collection_name: str, field_name: str, field_schema) -> None:
                pass

            def upsert(self, collection_name, points):
                pass

            def delete(self, collection_name, points_selector):
                pass

        # Patch the module-level symbol the CLI resolves at call time
        # (app.cli does `from qdrant_client import QdrantClient` inside the
        # command function), NOT the class's __new__ — patching __new__
        # globally corrupts QdrantClient for every later test.
        import qdrant_client

        monkeypatch.setattr(qdrant_client, "QdrantClient", FakeQdrant)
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
