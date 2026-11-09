"""Tests for POST /api/ingest multipart upload."""
from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import create_app


class FakeIngest:
    def __call__(self, saved_path: Path, original_name: str):
        return {"filename": original_name, "doc_id": "d-1", "chunks_count": 3, "error": None}


@pytest.fixture
def upload_client(clean_env, monkeypatch, tmp_path: Path):
    monkeypatch.setenv("QDRANT_URL", "https://example.qdrant.io:6333")
    monkeypatch.setenv("QDRANT_API_KEY", "k")
    monkeypatch.setenv("GEMINI_API_KEY", "g")
    monkeypatch.setenv("JINA_API_KEY", "j")

    app = create_app(ingest_hook=FakeIngest(), upload_dir=tmp_path / "uploads", max_upload_bytes=1024 * 1024)
    return TestClient(app), tmp_path / "uploads"


def test_upload_accepts_supported_files(upload_client) -> None:
    client, _ = upload_client
    resp = client.post(
        "/api/ingest",
        files=[
            ("files", ("a.txt", b"alpha content", "text/plain")),
            ("files", ("notes.pdf", b"%PDF-1.4 fake", "application/pdf")),
        ],
    )
    assert resp.status_code == 200
    body = resp.json()
    results = body["results"]
    assert len(results) == 2
    assert results[0]["filename"] == "a.txt"
    assert results[0]["chunks_count"] == 3
    assert results[1]["error"] is None


def test_upload_rejects_unsupported_extension(upload_client) -> None:
    client, _ = upload_client
    resp = client.post(
        "/api/ingest",
        files=[("files", ("evil.exe", b"MZ\x90", "application/octet-stream"))],
    )
    assert resp.status_code == 200  # per-file error, not request failure
    body = resp.json()
    assert body["results"][0]["error"] is not None
    assert "exe" in body["results"][0]["error"].lower() or "unsupported" in body["results"][0]["error"].lower()


def test_upload_rejects_oversized_file(upload_client) -> None:
    client, _ = upload_client
    big = b"x" * (2 * 1024 * 1024)  # 2MB > default 1MB test limit
    resp = client.post(
        "/api/ingest",
        files=[("files", ("big.txt", big, "text/plain"))],
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["results"][0]["error"] is not None
    assert "size" in body["results"][0]["error"].lower()


def test_upload_sanitizes_filenames(upload_client) -> None:
    client, upload_dir = upload_client
    resp = client.post(
        "/api/ingest",
        files=[("files", ("../../weird name!.txt", b"content", "text/plain"))],
    )
    assert resp.status_code == 200
    body = resp.json()
    # Original name reported, but no path components survive to disk
    assert body["results"][0]["filename"] == "../../weird name!.txt"
    for p in upload_dir.iterdir():
        assert ".." not in p.name
        assert "/" not in p.name and "\\" not in p.name


def test_temp_files_cleaned_after_ingest(upload_client) -> None:
    client, upload_dir = upload_client
    resp = client.post(
        "/api/ingest",
        files=[("files", ("clean.txt", b"content", "text/plain"))],
    )
    assert resp.status_code == 200
    assert list(upload_dir.iterdir()) == []  # no leftover temp files
