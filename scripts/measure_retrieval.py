"""Measure retrieval quality against the human-approved golden set.

Runs the exact production wiring (translate → hybrid → rerank) over every
case and reports recall@3, recall@5, MRR. Read-only: scroll + search only.
"""
from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path
from time import sleep

from app.evaluation.retrieval_eval import (
    GoldenCase,
    aggregate,
    case_expected_keys,
    classify_missing,
    load_golden_set,
    rank_case,
    source_key,
)


def _payload_of(result) -> dict:
    """Accept either raw payload dicts or SearchResult-like objects."""
    payload = getattr(result, "payload", None)
    return payload if payload is not None else result


def run_measurement(
    cases,
    search_fn,
    top_k: int = 10,
    existing_keys: set[str] | None = None,
    delay_seconds: float = 0.0,
) -> tuple[list[dict], dict]:
    """Run search_fn over every case; return per-case rows and the aggregate.

    A provider failure on one case yields an error row and measurement
    continues. When existing_keys is given (the source keys present in the
    index), a miss is flagged MISSING SOURCE only when its expected source
    no longer exists there. delay_seconds paces consecutive cases so
    rate-limited providers (Jina rerank 429s) recover between calls.
    """
    rows: list[dict] = []
    for index, case in enumerate(cases):
        if index and delay_seconds > 0:
            sleep(delay_seconds)
        base = {
            "id": case.id,
            "question": case.question,
            "language": case.language,
            "kind": case.kind,
            "expected": ", ".join(sorted(case_expected_keys(case))),
        }
        try:
            results = search_fn(case.question, top_k=top_k)
        except Exception as exc:  # one bad case must not discard the whole run
            rows.append(
                {**base, "hit": False, "rank": None,
                 "expected_keys": sorted(case_expected_keys(case)),
                 "error": f"{type(exc).__name__}: {exc}"}
            )
            continue
        ranked = [_payload_of(r) for r in results]
        row = rank_case(case, ranked)
        rows.append({**base, **row})
    if existing_keys is not None:
        rows = classify_missing(rows, existing_keys)
    return rows, aggregate(rows)


def format_report(rows: list[dict], summary: dict, generated_at: str) -> str:
    """Markdown report: title, date, aggregate metrics, per-case table."""
    lines = [
        "# Retrieval baseline",
        "",
        f"Generated: {generated_at}",
        "",
        "## Aggregate",
        "",
        f"- Cases: {summary['cases']}",
        f"- recall@3: {summary['recall@3']:.3f}",
        f"- recall@5: {summary['recall@5']:.3f}",
        f"- MRR: {summary['mrr']:.3f}",
    ]
    if summary.get("missing_sources"):
        lines.append(
            f"- MISSING SOURCE (expected source not found in the index; fix the "
            f"golden case or re-ingest): {', '.join(summary['missing_sources'])}"
        )
    errored = [r for r in rows if r.get("error")]
    if errored:
        lines.append(
            f"- ERRORS ({len(errored)} case(s) failed against the live providers): "
            + "; ".join(f"{r['id']}: {r['error']}" for r in errored)
        )
    lines += [
        "",
        "## Per case",
        "",
        "| id | question | expected | rank | hit |",
        "|---|---|---|---|---|",
    ]
    for row in rows:
        rank = row.get("rank")
        lines.append(
            f"| {row['id']} | {row.get('question', '')} | {row.get('expected', '')} "
            f"| {rank if rank is not None else '-'} | {'yes' if row['hit'] else 'no'} |"
        )
    return "\n".join(lines) + "\n"


def _existing_source_keys(client, collection_name: str) -> set[str]:
    """Source keys present in the index (read-only scroll), for MISSING SOURCE checks.

    Scrolls every point unfiltered — the collection has no payload index on
    content_type, and a filtered scroll would be rejected (and creating an
    index would mutate the collection, which this script must not do).
    """
    keys: set[str] = set()
    offset = None
    while True:
        records, offset = client.scroll(
            collection_name=collection_name,
            with_payload=["filename", "chunk_index", "content_type", "image_ref"],
            limit=512,
            offset=offset,
        )
        for record in records:
            payload = getattr(record, "payload", None) or {}
            keys.add(source_key(payload))
        if offset is None:
            break
    return keys


def _production_search_fn():
    """Wire the exact production search: translate → hybrid → rerank."""
    from app.core.config import get_settings
    from app.core.qdrant import get_qdrant_client
    from app.search.hybrid import search as hybrid_search
    from app.search.rerank import rerank_hybrid
    from app.search.translation import translate_query_to_english

    client = get_qdrant_client(get_settings())

    def search_fn(query: str, top_k: int):
        return hybrid_search(
            query,
            top_k=top_k,
            qdrant_client=client,
            translate_fn=translate_query_to_english,
            rerank_fn=rerank_hybrid,
        )

    return search_fn


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Measure retrieval quality against the golden set."
    )
    parser.add_argument(
        "--golden-set", type=Path, default=Path("data/golden_set.jsonl")
    )
    parser.add_argument("--top-k", type=int, default=10)
    parser.add_argument(
        "--delay",
        type=float,
        default=0.0,
        help="seconds to wait between cases (pace rate-limited providers, e.g. Jina 429s)",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=Path(
            f"docs/superpowers/evaluations/{date.today().isoformat()}-retrieval-baseline.md"
        ),
    )
    args = parser.parse_args()

    if not args.golden_set.exists():
        raise SystemExit(
            f"golden set not found: {args.golden_set}\n"
            "Create it first: run scripts/propose_golden_questions.py, review "
            "data/golden_set_candidates.jsonl, save the kept lines as "
            "data/golden_set.jsonl."
        )
    cases = load_golden_set(args.golden_set)
    if not cases:
        raise SystemExit(f"golden set is empty: {args.golden_set}")

    from app.core.config import get_settings
    from app.core.qdrant import COLLECTION_NAME, get_qdrant_client

    client = get_qdrant_client(get_settings())
    existing_keys = _existing_source_keys(client, COLLECTION_NAME)

    rows, summary = run_measurement(
        cases,
        _production_search_fn(),
        top_k=args.top_k,
        existing_keys=existing_keys,
        delay_seconds=args.delay,
    )
    report = format_report(rows, summary, generated_at=date.today().isoformat())

    print(report)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(report, encoding="utf-8")
    print(f"report written to {args.out}")


if __name__ == "__main__":
    main()
