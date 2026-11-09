"""End-to-end smoke test with stubbed providers: ingest → search → delete → health."""
from __future__ import annotations

import uuid as uuid_mod

import pytest
from fastapi.testclient import TestClient

from app.main import create_app


class StubSearch:
    """Returns the ingested document's chunk when the query matches."""

    def __init__(self) -> None:
        self.docs: dict[str, dict] = {}

    def __call__(self, query: str, top_k: int = 10):
        results = []
        for doc_id, payload in self.docs.items():
            if query.lower() in payload["text"].lower():
                results.append(
                    type(
                        "R",
                        (),
                        {
                            "payload": payload,
                            "rrf_score": 0.9,
                            "rerank_score": None,
                            "snippet": payload["text"][:100],
                        },
                    )()
                )
        return results[:top_k]


class StubDelete:
    def __init__(self, store: StubSearch) -> None:
        self.store = store
        self.deleted: list[str] = []

    def __call__(self, doc_id: str) -> None:
        self.deleted.append(doc_id)
        self.store.docs.pop(doc_id, None)


class StubIngest:
    def __init__(self, store: StubSearch) -> None:
        self.store = store

    def __call__(self, saved_path, original_name: str) -> dict:
        doc_id = str(uuid_mod.uuid4())
        text = saved_path.read_text(encoding="utf-8")
        self.store.docs[doc_id] = {
            "doc_id": doc_id,
            "filename": original_name,
            "chunk_index": 0,
            "page": None,
            "language": "en",
            "text": text,
        }
        return {"filename": original_name, "doc_id": doc_id, "chunks_count": 1, "error": None}


@pytest.fixture
def smoke_client(tmp_path):
    store = StubSearch()
    app = create_app(
        search_fn=StubSearch.__call__(store) if False else store,
        qdrant_delete=StubDelete(store),
        ingest_hook=StubIngest(store),
        upload_dir=tmp_path / "uploads",
        images_dir=tmp_path / "images",
    )
    return TestClient(app), store


def test_smoke_ingest_search_delete_health(smoke_client) -> None:
    client, store = smoke_client

    # 1. Health before ingest: zero docs
    health = client.get("/api/health").json()
    assert health["status"] == "ok"

    # 2. Ingest a synthetic TXT document
    upload = client.post(
        "/api/ingest",
        files=[("files", ("smoke.txt", b"smoke test document body", "text/plain"))],
    )
    assert upload.status_code == 200
    results = upload.json()["results"]
    assert results[0]["error"] is None
    doc_id = results[0]["doc_id"]

    # 3. Search finds it
    found = client.post("/api/search", json={"query": "smoke test"}).json()
    assert len(found["results"]) == 1
    assert found["results"][0]["payload"]["doc_id"] == doc_id

    # 4. Delete it
    deleted = client.delete(f"/api/docs/{doc_id}")
    assert deleted.status_code == 200

    # 5. Search no longer finds it
    gone = client.post("/api/search", json={"query": "smoke test"}).json()
    assert len(gone["results"]) == 0


def test_server_config_binds_loopback_only() -> None:
    """The documented run command must bind 127.0.0.1 (local-only boundary)."""
    readme = __import__("pathlib").Path("README.md").read_text(encoding="utf-8")
    assert "127.0.0.1" in readme
