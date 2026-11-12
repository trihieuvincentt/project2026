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


def case_expected_keys(case: GoldenCase) -> set[str]:
    """Keys of the case's expected + acceptable sources."""
    return {source_key(src) for src in case.expected} | {
        source_key(src) for src in case.acceptable
    }


def rank_case(case: GoldenCase, ranked_payloads: list[dict]) -> dict:
    """Rank one case against retrieved payloads in best-first order.

    Returns {"id", "hit", "rank", "expected_keys"}; rank is the 1-based
    position of the best matching source, None when nothing matched. A miss
    is just a miss here — whether the expected source still exists in the
    index is decided by classify_missing against the live index keys.
    """
    expected = case_expected_keys(case)
    for position, payload in enumerate(ranked_payloads, start=1):
        if source_key(payload) in expected:
            return {"id": case.id, "hit": True, "rank": position, "expected_keys": sorted(expected)}
    return {"id": case.id, "hit": False, "rank": None, "expected_keys": sorted(expected)}


def classify_missing(rows: list[dict], existing_keys: set[str]) -> list[dict]:
    """Flag a miss as MISSING SOURCE only when none of its expected keys
    exist in the index; a genuine retrieval miss (source exists, ranked low
    or not at all) is left unflagged.
    """
    out: list[dict] = []
    for row in rows:
        row = dict(row)
        keys = row.get("expected_keys") or []
        if row.get("hit") or any(k in existing_keys for k in keys):
            row.pop("missing_source", None)
        else:
            row["missing_source"] = ", ".join(sorted(keys))
        out.append(row)
    return out


def aggregate(rows: list[dict], k_values: tuple[int, ...] = (3, 5)) -> dict:
    """Aggregate per-case rows into recall@k, MRR, and missing sources."""
    total = len(rows)
    summary: dict = {"cases": total}
    for k in k_values:
        hits = sum(1 for r in rows if r.get("rank") is not None and r["rank"] <= k)
        summary[f"recall@{k}"] = hits / total if total else 0.0
    rr = sum(1.0 / r["rank"] for r in rows if r.get("rank") is not None)
    summary["mrr"] = rr / total if total else 0.0
    summary["missing_sources"] = [r["id"] for r in rows if r.get("missing_source")]
    return summary
