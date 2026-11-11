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


def test_ingest_hook_runs_off_event_loop(clean_env, monkeypatch, tmp_path: Path) -> None:
    """Captioning a 40-image PDF takes minutes: the sync hook must run in a
    worker thread, or it freezes every concurrent request on the loop."""
    import threading

    monkeypatch.setenv("QDRANT_URL", "https://example.qdrant.io:6333")
    monkeypatch.setenv("QDRANT_API_KEY", "k")
    monkeypatch.setenv("GEMINI_API_KEY", "g")
    monkeypatch.setenv("JINA_API_KEY", "j")

    hook_tids: list[int] = []

    def hook(path, name):
        hook_tids.append(threading.get_ident())
        return {"filename": name, "doc_id": "d", "chunks_count": 1, "error": None}

    app = create_app(ingest_hook=hook, upload_dir=tmp_path / "uploads")

    from fastapi import APIRouter

    probe = APIRouter()

    @probe.get("/loop-tid")
    async def loop_tid() -> dict:
        return {"tid": threading.get_ident()}

    app.include_router(probe)

    client = TestClient(app)
    # One portal (one event loop thread) shared by both requests, so the
    # comparison is meaningful.
    with client:
        client.post("/api/ingest", files=[("files", ("a.txt", b"x", "text/plain"))])
        loop_tid_value = client.get("/loop-tid").json()["tid"]

    assert hook_tids, "hook must have run"
    assert hook_tids[0] != loop_tid_value, "ingest hook ran on the event loop thread"


def test_real_ingest_hook_reports_images_count(clean_env, monkeypatch, tmp_path: Path) -> None:
    """The production ingest hook must surface IngestResult.images_count."""
    import types

    import app.ingest.pipeline as pl
    from app.main import _real_ingest_hook

    monkeypatch.setenv("QDRANT_URL", "https://example.qdrant.io:6333")
    monkeypatch.setenv("QDRANT_API_KEY", "k")
    monkeypatch.setenv("GEMINI_API_KEY", "g")
    monkeypatch.setenv("JINA_API_KEY", "j")

    def fake_ingest(path, qdrant_client=None, **kwargs):
        return types.SimpleNamespace(
            filename="x.pdf", doc_id="d", chunks_count=4, error=None, images_count=3
        )

    monkeypatch.setattr(pl, "ingest_file", fake_ingest)

    run = _real_ingest_hook(object())
    result = run(tmp_path / "x.pdf", "x.pdf")

    assert result["images_count"] == 3


def test_ui_shows_image_count_when_present() -> None:
    app_js = (
        Path(__file__).resolve().parent.parent.parent / "web" / "app.js"
    ).read_text(encoding="utf-8")
    assert "images_count" in app_js
