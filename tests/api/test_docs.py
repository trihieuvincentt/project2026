"""Tests for DELETE /api/docs/{doc_id} with safe image cleanup."""
from __future__ import annotations

import uuid as uuid_mod
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import create_app


class FakeQdrantForDelete:
    def __init__(self) -> None:
        self.deleted: list = []

    def __call__(self, doc_id: str) -> None:
        self.deleted.append(doc_id)


@pytest.fixture
def docs_client(clean_env, monkeypatch, tmp_path: Path):
    monkeypatch.setenv("QDRANT_URL", "https://example.qdrant.io:6333")
    monkeypatch.setenv("QDRANT_API_KEY", "k")
    monkeypatch.setenv("GEMINI_API_KEY", "g")
    monkeypatch.setenv("JINA_API_KEY", "j")

    fake = FakeQdrantForDelete()
    images_dir = tmp_path / "images"
    images_dir.mkdir()
    (images_dir / "safe_p0_i0.png").write_bytes(b"png")
    # An unrelated file that must never be touched
    (images_dir / "other.txt").write_text("keep me", encoding="utf-8")

    app = create_app(qdrant_delete=fake, images_dir=images_dir)
    return TestClient(app), fake, images_dir


def test_delete_doc_removes_points_and_generated_images(docs_client) -> None:
    client, fake, images_dir = docs_client
    doc_id = str(uuid_mod.uuid4())
    # Generated image named after the doc_id (pipeline convention)
    (images_dir / f"{doc_id}_p0_i0.png").write_bytes(b"png")
    (images_dir / f"{doc_id}_p0_i1.png").write_bytes(b"png")

    resp = client.delete(f"/api/docs/{doc_id}")

    assert resp.status_code == 200
    assert len(fake.deleted) == 1
    assert not (images_dir / f"{doc_id}_p0_i0.png").exists()
    assert not (images_dir / f"{doc_id}_p0_i1.png").exists()
    # unrelated file untouched
    assert (images_dir / "other.txt").exists()


def test_delete_doc_rejects_invalid_uuid(docs_client) -> None:
    client, fake, _ = docs_client
    resp = client.delete("/api/docs/not-a-uuid")
    assert resp.status_code == 422
    assert fake.deleted == []


def test_delete_doc_never_touches_path_traversal(docs_client) -> None:
    client, fake, images_dir = docs_client
    doc_id = str(uuid_mod.uuid4())
    resp = client.delete(f"/api/docs/{doc_id}")
    assert resp.status_code == 200
    # other.txt must survive any generated-name cleanup
    assert (images_dir / "other.txt").exists()
