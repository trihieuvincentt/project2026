"""Health dependency supplying collection statistics to the health endpoint.

Tests replace this dependency with a stub; the real implementation reads
counts from the Qdrant collection (Task 5 wires it up).
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class QdrantHealthDependency:
    """Provides points_count / documents_count for GET /api/health."""

    points_count: int = 0
    documents_count: int = 0

    @classmethod
    def from_counts(cls, points_count: int, documents_count: int) -> "QdrantHealthDependency":
        return cls(points_count=points_count, documents_count=documents_count)

    def counts(self) -> tuple[int, int]:
        return self.points_count, self.documents_count
