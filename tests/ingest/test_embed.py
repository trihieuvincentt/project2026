"""Tests for Gemini embedding with fake client (dimension, task type, batching, retries)."""
from __future__ import annotations

import pytest

from app.core.retry import TransientError
from app.ingest.embed import embed_documents, embed_query


class _FakeModels:
    def __init__(self, dim: int, calls: list, fail_count: int | None = None) -> None:
        self._dim = dim
        self._calls = calls
        self._fail_count = fail_count

    def embed_content(self, *, model, contents, config):
        self._calls.append({"model": model, "n": len(contents), "config": config})
        if self._fail_count is not None and len(self._calls) > self._fail_count:
            return type("R", (), {"embeddings": []})()
        return type(
            "R",
            (),
            {
                "embeddings": [
                    type("Emb", (), {"values": [0.01 * (i + 1)] * self._dim})
                    for i in range(len(contents))
                ]
            },
        )()


class FakeGemini:
    """Test double for google.genai Client."""

    def __init__(self, dim: int = 3072, fail_count: int | None = None) -> None:
        self.calls: list = []
        self.models = _FakeModels(dim, self.calls, fail_count)


def test_embed_documents_uses_retrieval_document_task_type() -> None:
    fake = FakeGemini()
    vectors = embed_documents(["hello world"], client=fake)

    assert len(vectors) == 1
    assert len(vectors[0]) == 3072
    assert fake.calls[0]["config"].task_type == "RETRIEVAL_DOCUMENT"


def test_embed_documents_batches_capped_around_100() -> None:
    fake = FakeGemini()
    texts = [f"text {i}" for i in range(250)]
    vectors = embed_documents(texts, client=fake, batch_size=100)

    assert len(vectors) == 250
    batch_sizes = [c["n"] for c in fake.calls]
    assert batch_sizes == [100, 100, 50]


def test_embed_documents_validates_response_dimensions() -> None:
    fake = FakeGemini(dim=768)  # wrong dimension

    with pytest.raises(ValueError):
        embed_documents(["hello"], client=fake)


def test_embed_documents_response_count_must_match() -> None:
    fake = FakeGemini(fail_count=1)  # second batch returns empty embeddings

    with pytest.raises(ValueError):
        embed_documents([f"t{i}" for i in range(150)], client=fake, batch_size=100)


def test_embed_retries_transient_rate_limit() -> None:
    """429-style transient failures retry with backoff, then succeed."""

    class FlakyModels:
        def __init__(self) -> None:
            self.calls: list = []

        def embed_content(self, *, model, contents, config):
            self.calls.append(len(contents))
            if len(self.calls) < 3:
                raise TransientError("429 rate limited")
            return type(
                "R",
                (),
                {
                    "embeddings": [
                        type("Emb", (), {"values": [0.1] * 3072})
                        for _ in contents
                    ]
                },
            )()

    class FlakyClient:
        def __init__(self) -> None:
            self.models = FlakyModels()

    client = FlakyClient()
    vectors = embed_documents(["hello"], client=client)
    assert len(vectors) == 1
    assert client.models.calls == [1, 1, 1]  # two transient failures retried


def test_embed_does_not_retry_permanent_errors() -> None:
    class PermanentModels:
        def embed_content(self, *, model, contents, config):
            raise ValueError("invalid request")

    class PermanentClient:
        def __init__(self) -> None:
            self.models = PermanentModels()

    client = PermanentClient()
    with pytest.raises(ValueError):
        embed_documents(["hello"], client=client)


def test_embed_query_uses_retrieval_query_task_type() -> None:
    fake = FakeGemini()
    vector = embed_query("hello world", client=fake)

    assert len(vector) == 3072
    assert fake.calls[0]["config"].task_type == "RETRIEVAL_QUERY"
