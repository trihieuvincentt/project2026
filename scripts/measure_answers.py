"""Measure the production answer layer over the golden set with a source-grounded
Gemini judge. (Wiring lives in main(); this module's logic is unit-tested without
network.)"""
from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path
from time import sleep

from app.evaluation.answer_eval import aggregate, parse_citations, parse_verdict
from app.evaluation.retrieval_eval import GoldenCase, load_golden_set
from app.search.answer import AnswerResult, MAX_CONTEXT_IMAGES, MAX_CONTEXT_SNIPPETS

# The exact production search wiring, imported so the retrieval and answer
# baselines cannot drift apart. Package context (pytest, python -m) resolves
# the repo-root path; a direct `python scripts/measure_answers.py` run has the
# scripts dir as sys.path[0] instead, so fall back to the sibling module name.
try:
    from scripts.measure_retrieval import _production_search_fn
except ModuleNotFoundError:  # direct script run: repo root is not on sys.path
    from measure_retrieval import _production_search_fn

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


def _production_judge_fn(images_dir: Path | None = None):
    """Wire the real Gemini judge: the answer model's exact context, JSON mode,
    temperature 0, bounded retry — mirroring app/search/answer.py's call style."""
    from google import genai
    from google.genai import types

    from app.core.config import get_settings
    from app.core.retry import TransientError, with_retries
    from app.evaluation.answer_eval import JUDGE_MODEL, build_judge_prompt
    from app.search.answer import DEFAULT_IMAGES_DIR, _image_parts

    client = genai.Client(api_key=get_settings().gemini_api_key)

    def judge_fn(
        question: str, answer: str, source_texts: list[str], image_results: list
    ) -> str:
        parts = [
            types.Part.from_text(text=build_judge_prompt(question, answer, source_texts))
        ]
        parts.extend(_image_parts(image_results, images_dir or DEFAULT_IMAGES_DIR))

        def call() -> str:
            try:
                response = client.models.generate_content(
                    model=JUDGE_MODEL,
                    contents=[types.Content(role="user", parts=parts)],
                    config=types.GenerateContentConfig(
                        temperature=0,
                        response_mime_type="application/json",
                    ),
                )
            except TimeoutError as exc:
                raise TransientError(f"judge timeout: {exc}") from exc
            except ConnectionError as exc:
                raise TransientError(f"judge connection error: {exc}") from exc
            text = (response.text or "").strip()
            if not text:
                raise ValueError("empty judge reply")
            return text

        return with_retries(call, attempts=2, base_delay=0.5)

    return judge_fn


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Measure answer quality (LLM-judged) against the golden set."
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
            f"docs/superpowers/evaluations/{date.today().isoformat()}-answer-baseline.md"
        ),
    )
    args = parser.parse_args()

    cases = load_golden_set(args.golden_set)
    if not cases:
        raise SystemExit(f"golden set is empty: {args.golden_set}")

    # _production_search_fn (the exact production wiring) is imported at module
    # level with a direct-run fallback — see the comment there.
    from app.search.answer import generate_answer

    rows, summary = run_measurement(
        cases,
        _production_search_fn(),
        generate_answer,
        _production_judge_fn(),
        top_k=args.top_k,
        delay_seconds=args.delay,
    )
    report = format_report(rows, summary, generated_at=date.today().isoformat())

    print(report)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(report, encoding="utf-8")
    print(f"report written to {args.out}")


if __name__ == "__main__":
    main()
