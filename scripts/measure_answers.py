"""Measure the production answer layer over the golden set with a source-grounded
Gemini judge. (Wiring lives in main(); this module's logic is unit-tested without
network.)"""
from __future__ import annotations

from time import sleep

from app.evaluation.answer_eval import aggregate, parse_citations, parse_verdict
from app.evaluation.retrieval_eval import GoldenCase
from app.search.answer import AnswerResult, MAX_CONTEXT_IMAGES, MAX_CONTEXT_SNIPPETS

ANSWER_FAILURE_MARK = "Xin lỗi, hệ thống đang gặp sự cố"
ANSWER_EXCERPT_CHARS = 120
QUESTION_EXCERPT_CHARS = 60
PROBLEM_EXCERPT_CHARS = 100


def _excerpt(text: str, limit: int) -> str:
    """Collapse whitespace and truncate for the report table."""
    return " ".join(text.split())[:limit]


def _payload_of(result) -> dict:
    """Accept either raw payload dicts or SearchResult-like objects."""
    payload = getattr(result, "payload", None)
    return payload if payload is not None else result


def _select_context(results: list) -> tuple[list[str], list]:
    """The exact context the answer model saw: the top-5 full chunk texts
    (never the truncated display snippet) and the image results among the
    same slice, capped at MAX_CONTEXT_IMAGES. The judge gets nothing else.
    """
    top = results[:MAX_CONTEXT_SNIPPETS]
    source_texts = []
    for r in top:
        payload = _payload_of(r)
        source_texts.append(payload.get("text") or getattr(r, "snippet", "") or "")
    image_results = [
        r for r in top if _payload_of(r).get("content_type") == "image"
    ][:MAX_CONTEXT_IMAGES]
    return source_texts, image_results


def _failed_row(base: dict, message: str, answer_text: str = "") -> dict:
    """A search/answer failure row: counts as a failed case in the rates."""
    return {
        **base,
        "answer": _excerpt(answer_text, ANSWER_EXCERPT_CHARS),
        "faithful": False,
        "citations_ok": False,
        "relevant": False,
        "answer_ok": False,
        "problem": message,
        "error": message,
    }


def run_measurement(
    cases: list[GoldenCase],
    search_fn,
    answer_fn,
    judge_fn,
    top_k: int = 10,
    delay_seconds: float = 0.0,
) -> tuple[list[dict], dict]:
    """Run the full production loop (search → answer → judge) over every case.

    One row per case; a provider or parse failure yields an explicit error
    row and the run continues. An answer failure counts as a failed case in
    the rates; a judge failure is excluded (the aggregate's denominator is
    the judged cases). delay_seconds paces consecutive cases so rate-limited
    providers recover between calls.
    """
    rows: list[dict] = []
    for index, case in enumerate(cases):
        if index and delay_seconds > 0:
            sleep(delay_seconds)
        base = {"id": case.id, "question": case.question}

        try:
            results = search_fn(case.question, top_k=top_k)
        except Exception as exc:  # one bad case must not discard the whole run
            rows.append(_failed_row(base, f"search failed: {type(exc).__name__}: {exc}"))
            continue

        try:
            answer: AnswerResult = answer_fn(case.question, results)
        except Exception as exc:
            rows.append(_failed_row(base, f"answer failed: {type(exc).__name__}: {exc}"))
            continue
        answer_text = answer.answer
        if answer_text.startswith(ANSWER_FAILURE_MARK):
            rows.append(_failed_row(base, "answer generation failed", answer_text))
            continue

        source_texts, image_results = _select_context(results)
        # Mechanical citation sanity — display-only, never changes a score.
        flags: list[str] = []
        citations = parse_citations(answer_text, len(source_texts))
        if citations["out_of_range"]:
            nums = ", ".join(str(n) for n in citations["out_of_range"])
            flags.append(f"OUT-OF-RANGE [Nguồn {nums}]")
        if not citations["any_citation"]:
            flags.append("NO-CITATION")

        try:
            verdict = parse_verdict(
                judge_fn(case.question, answer_text, source_texts, image_results)
            )
        except Exception as exc:
            rows.append(
                {
                    **base,
                    "answer": _excerpt(answer_text, ANSWER_EXCERPT_CHARS),
                    "judge_error": f"{type(exc).__name__}: {exc}",
                    "problem": f"judge_error: {exc}",
                }
            )
            continue

        row = {
            **base,
            "answer": _excerpt(answer_text, ANSWER_EXCERPT_CHARS),
            "faithful": verdict["faithful"],
            "citations_ok": verdict["citations_ok"],
            "relevant": verdict["relevant"],
            "answer_ok": (
                verdict["faithful"] and verdict["citations_ok"] and verdict["relevant"]
            ),
            "problem": verdict["problem"],
        }
        if flags:
            row["flags"] = flags
        rows.append(row)
    return rows, aggregate(rows)


def format_report(rows: list[dict], summary: dict, generated_at: str) -> str:
    """Markdown report: title, date, aggregate rates, per-case table."""
    lines = [
        "# Answer baseline",
        "",
        f"Generated: {generated_at}",
        "",
        "## Aggregate",
        "",
        f"- Cases: {summary['cases']}",
        f"- Judged: {summary['judged']} (judge errors excluded from rates)",
        f"- faithful_rate: {summary['faithful_rate']:.3f}",
        f"- citations_ok_rate: {summary['citations_ok_rate']:.3f}",
        f"- relevant_rate: {summary['relevant_rate']:.3f}",
        f"- answer_ok_rate: {summary['answer_ok_rate']:.3f}",
    ]
    if summary.get("errors"):
        lines.append(
            f"- ERRORS ({len(summary['errors'])}): " + "; ".join(summary["errors"])
        )
    lines += [
        "",
        "## Per case",
        "",
        "| id | question | answer | faithful | cites | relevant | ok | flags | problem |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for row in rows:
        flags = ", ".join(row.get("flags", [])) or "-"
        lines.append(
            f"| {row['id']} | {_excerpt(row.get('question', ''), QUESTION_EXCERPT_CHARS)} "
            f"| {_excerpt(row.get('answer', ''), ANSWER_EXCERPT_CHARS)} "
            f"| {'yes' if row.get('faithful') else 'no'} "
            f"| {'yes' if row.get('citations_ok') else 'no'} "
            f"| {'yes' if row.get('relevant') else 'no'} "
            f"| {'yes' if row.get('answer_ok') else 'no'} "
            f"| {flags} "
            f"| {_excerpt(row.get('problem', ''), PROBLEM_EXCERPT_CHARS)} |"
        )
    return "\n".join(lines) + "\n"
