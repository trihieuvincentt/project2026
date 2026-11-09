"""Tests for bounded retry on transient provider errors."""
from __future__ import annotations

import pytest

from app.core.retry import TransientError, with_retries


def test_retries_transient_then_succeeds() -> None:
    calls = {"n": 0}

    def flaky():
        calls["n"] += 1
        if calls["n"] < 3:
            raise TransientError("rate limited")
        return "ok"

    assert with_retries(flaky, attempts=3, base_delay=0) == "ok"
    assert calls["n"] == 3


def test_permanent_error_not_retried() -> None:
    calls = {"n": 0}

    def broken():
        calls["n"] += 1
        raise ValueError("invalid request")

    with pytest.raises(ValueError):
        with_retries(broken, attempts=3, base_delay=0)
    assert calls["n"] == 1


def test_exhausts_attempts() -> None:
    calls = {"n": 0}

    def always_transient():
        calls["n"] += 1
        raise TransientError("429 too many requests")

    with pytest.raises(TransientError):
        with_retries(always_transient, attempts=3, base_delay=0)
    assert calls["n"] == 3


def test_backoff_is_bounded() -> None:
    import time

    def always_transient():
        raise TransientError("down")

    start = time.monotonic()
    with pytest.raises(TransientError):
        with_retries(always_transient, attempts=4, base_delay=0.05, max_delay=0.1)
    elapsed = time.monotonic() - start
    # 0.05 + 0.1 + 0.1 = 0.25s total; capped by max_delay
    assert elapsed < 2.0
