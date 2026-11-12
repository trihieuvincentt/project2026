"""Golden set case model, loading, matching, and retrieval metrics."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

_REQUIRED_FIELDS = ("id", "question", "language", "kind", "expected")


@dataclass
class GoldenCase:
    id: str
    question: str
    language: str
    kind: str  # "text" or "image"
    expected: list[dict]
    acceptable: list[dict] = field(default_factory=list)
    notes: str = ""


def load_golden_set(path: Path) -> list[GoldenCase]:
    """Read a JSONL golden set, skipping blank lines.

    Raises ValueError naming the offending line for malformed JSON or a
    missing required field.
    """
    cases: list[GoldenCase] = []
    with open(path, encoding="utf-8") as fh:
        for line_no, raw in enumerate(fh, start=1):
            line = raw.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}: line {line_no}: invalid JSON: {exc}") from exc
            if not isinstance(obj, dict):
                raise ValueError(f"{path}: line {line_no}: expected a JSON object")
            missing = [f for f in _REQUIRED_FIELDS if f not in obj]
            if missing:
                raise ValueError(f"{path}: line {line_no}: missing field(s): {', '.join(missing)}")
            cases.append(
                GoldenCase(
                    id=obj["id"],
                    question=obj["question"],
                    language=obj["language"],
                    kind=obj["kind"],
                    expected=obj["expected"],
                    acceptable=obj.get("acceptable", []),
                    notes=obj.get("notes", ""),
                )
            )
    return cases


def source_key(payload: dict) -> str:
    """Canonical comparison key for a retrieved payload.

    Text chunks: ``filename#chunk:N``; image points: ``filename#image:ref``.
    """
    filename = payload.get("filename", "")
    if payload.get("content_type") == "image" or "image_ref" in payload:
        return f"{filename}#image:{payload.get('image_ref')}"
    return f"{filename}#chunk:{payload.get('chunk_index')}"
