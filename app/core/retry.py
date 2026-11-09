"""Bounded retry with exponential backoff for transient provider failures."""
from __future__ import annotations

import time
from typing import Callable, TypeVar

T = TypeVar("T")


class TransientError(Exception):
    """Retryable provider failure: 429, 5xx, timeouts, network errors."""


def with_retries(
    fn: Callable[[], T],
    *,
    attempts: int = 3,
    base_delay: float = 0.5,
    max_delay: float = 8.0,
) -> T:
    """Run fn() with bounded retries on TransientError.

    delay_i = min(base_delay * 2**i, max_delay) before each retry.
    """
    last_exc: Exception | None = None
    for attempt in range(attempts):
        try:
            return fn()
        except TransientError as exc:
            last_exc = exc
            if attempt < attempts - 1:
                time.sleep(min(base_delay * (2 ** attempt), max_delay))
    raise last_exc