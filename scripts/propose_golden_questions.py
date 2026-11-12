"""Propose candidate golden questions from the indexed corpus (Gemini).

Writes one JSON object per line to ``data/golden_set_candidates.jsonl`` for
human review — AI proposes, the human keeps, edits, or deletes. Nothing here
ever touches ``data/golden_set.jsonl``.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from app.core.retry import TransientError, with_retries

PROPOSE_MODEL = "gemini-3.8-flash"
PROPOSE_TEMPERATURE = 0.4

_PROMPT_TEMPLATE = (
    "You are writing one retrieval test question.\n"
    "\n"
    "Source content:\n"
    "\"\"\"\n"
    "{text}\n"
    "\"\"\"\n"
    "\n"
    "Write exactly ONE question in {language} whose answer is contained in the "
    "content above. The question must be answerable ONLY from this content. "
    "Do not mention the source, the file name, or the section title in the "
    "question. Reply with the question text only — no quotes, no explanation."
)


def build_prompt(payload: dict) -> str:
    """Instruction asking Gemini for one question answerable only from the content."""
    return _PROMPT_TEMPLATE.format(
        text=payload.get("text", ""),
        language=payload.get("language", "en"),
    )


def _default_client():
    from google import genai

    from app.core.config import get_settings

    return genai.Client(api_key=get_settings().gemini_api_key)


def _ask(client, payload: dict) -> str:
    def call() -> str:
        from google.genai import types

        try:
            response = client.models.generate_content(
                model=PROPOSE_MODEL,
                contents=[build_prompt(payload)],
                config=types.GenerateContentConfig(temperature=PROPOSE_TEMPERATURE),
            )
        except TimeoutError as exc:
            raise TransientError(f"propose timeout: {exc}") from exc
        except ConnectionError as exc:
            raise TransientError(f"propose connection error: {exc}") from exc
        return (response.text or "").strip()

    return with_retries(call, attempts=2, base_delay=0.5)


def propose_questions(sources: list[dict], client=None) -> list[dict]:
    """One question per source; a failing source yields no entry (never raises)."""
    if client is None:
        client = _default_client()
    out: list[dict] = []
    for src in sources:
        try:
            question = _ask(client, src)
        except Exception:
            continue
        if not question:
            continue
        out.append(
            {
                "question": question,
                "filename": src.get("filename"),
                "chunk_index": src.get("chunk_index"),
                "image_ref": src.get("image_ref"),
                "language": src.get("language", "unknown"),
            }
        )
    return out


def sample_sources(payloads: list[dict], limit: int) -> list[dict]:
    """Deterministic even spread across documents.

    Groups by filename (sorted), prefers chunks whose text contains a table
    (``|``) or an ``image_refs`` entry, then round-robins across documents.
    """
    by_file: dict[str, list[dict]] = {}
    for payload in sorted(payloads, key=lambda p: (p.get("filename", ""), p.get("chunk_index", 0))):
        by_file.setdefault(payload.get("filename", ""), []).append(payload)

    def preferred_first(group: list[dict]) -> list[dict]:
        return sorted(
            group,
            key=lambda p: 0 if ("|" in p.get("text", "") or p.get("image_refs")) else 1,
        )

    groups = [preferred_first(by_file[name]) for name in sorted(by_file)]
    sampled: list[dict] = []
    while len(sampled) < limit and any(groups):
        for group in groups:
            if group and len(sampled) < limit:
                sampled.append(group.pop(0))
    return sampled


def _scroll_payloads(client, collection_name: str, limit: int) -> list[dict]:
    """Scroll chunk/image payloads from the index (read-only)."""
    payloads: list[dict] = []
    offset = None
    while len(payloads) < limit:
        records, offset = client.scroll(
            collection_name=collection_name,
            with_payload=True,
            limit=256,
            offset=offset,
        )
        for record in records:
            payload = getattr(record, "payload", None) or {}
            if payload.get("text"):
                payloads.append(payload)
        if offset is None:
            break
    return payloads


def to_golden_cases(proposals: list[dict]) -> list[dict]:
    """Candidate records in golden-case shape with provisional ids (c01, …),
    so lines kept verbatim load through load_golden_set without edits."""
    records: list[dict] = []
    for index, item in enumerate(proposals, start=1):
        records.append(
            {
                "id": f"c{index:02d}",
                "question": item["question"],
                "language": item["language"],
                "kind": "image" if item["image_ref"] else "text",
                "expected": (
                    [{"filename": item["filename"], "image_ref": item["image_ref"]}]
                    if item["image_ref"]
                    else [{"filename": item["filename"], "chunk_index": item["chunk_index"]}]
                ),
                "acceptable": [],
                "notes": "proposed by gemini — review before keeping",
            }
        )
    return records


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Propose candidate golden questions from the indexed corpus."
    )
    parser.add_argument("--limit", type=int, default=30, help="max sources to sample")
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("data/golden_set_candidates.jsonl"),
        help="output JSONL path for human review",
    )
    args = parser.parse_args()

    from app.core.config import get_settings
    from app.core.qdrant import COLLECTION_NAME, get_qdrant_client

    settings = get_settings()
    client = get_qdrant_client(settings)
    payloads = _scroll_payloads(client, COLLECTION_NAME, limit=args.limit * 3)
    if not payloads:
        raise SystemExit("index is empty — ingest documents first")

    sources = sample_sources(payloads, limit=args.limit)
    proposals = propose_questions(sources)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as fh:
        for record in to_golden_cases(proposals):
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")
    print(f"wrote {len(proposals)} candidates to {args.out}")


if __name__ == "__main__":
    main()
