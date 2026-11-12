"""Measure retrieval quality against the human-approved golden set.

Runs the exact production wiring (translate → hybrid → rerank) over every
case and reports recall@3, recall@5, MRR. Read-only: scroll + search only.
"""
from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path

from app.evaluation.retrieval_eval import (
    GoldenCase,
    aggregate,
    load_golden_set,
    rank_case,
    source_key,
)


def _payload_of(result) -> dict:
    """Accept either raw payload dicts or SearchResult-like objects."""
    payload = getattr(result, "payload", None)
    return payload if payload is not None else result


def run_measurement(cases, search_fn, top_k: int = 10) -> tuple[list[dict], dict]:
    """Run search_fn over every case; return per-case rows and the aggregate."""
    rows: list[dict] = []
    for case in cases:
        results = search_fn(case.question, top_k=top_k)
        ranked = [_payload_of(r) for r in results]
        row = rank_case(case, ranked)
        rows.append(
            {
                "id": case.id,
                "question": case.question,
                "language": case.language,
                "kind": case.kind,
                "expected": ", ".join(sorted(row["expected_keys"])),
                **row,
            }
        )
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
            f"- MISSING SOURCE (expected source not found in the ranked results): "
            f"{', '.join(summary['missing_sources'])}"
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

    rows, summary = run_measurement(cases, _production_search_fn(), top_k=args.top_k)
    report = format_report(rows, summary, generated_at=date.today().isoformat())

    print(report)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(report, encoding="utf-8")
    print(f"report written to {args.out}")


if __name__ == "__main__":
    main()
