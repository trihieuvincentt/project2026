# Answer evaluation (LLM-judged, source-grounded) — short design

Date: 2026-11-17
Status: awaiting approval

## Intent / why

The golden set now measures retrieval (baseline recall@5 = 1.000, MRR =
1.000 over 27 cases), but the layer the user actually sees — the generated
answer — is judged by feel. `generate_answer` (app/search/answer.py) takes
the top-5 retrieved sources, builds `[Nguồn X]` context (full chunk text +
up to 3 retrieved images as bytes), and asks gemini-3.8-flash to answer
only from the documents, citing as [Nguồn X]. A wrong answer today would be
found by luck. This feature adds a measurement: run the full production
loop (search → answer) over the golden set, then have a Gemini judge score
each answer against the exact sources the answer model saw. Every future
change to the answer prompt, model, or context assembly gets a before/after
number.

## Goals

- `app/evaluation/answer_eval.py`: pure logic — citation parsing, judge
  output parsing, aggregation. Unit-tested without network.
- `scripts/measure_answers.py`: runs production search + generate_answer
  per golden case, calls the judge, prints a per-case table plus aggregate
  (faithful rate, citation-accuracy rate, relevance rate), writes a dated
  report to `docs/superpowers/evaluations/YYYY-MM-DD-answer-baseline.md`.
- Judge criteria, binary per case: **faithful** (every claim in the answer
  is supported by the provided sources), **citations_ok** (each [Nguồn X]
  actually supports the claim it is attached to; no cited source contradicts
  the answer), **relevant** (the answer addresses the question asked).
  Each case also carries the judge's one-line `problem` note for audit.
- The judge sees the SAME context the answer model saw: full chunk texts,
  and image bytes for image points (read from `data/images/`) — the judge
  model is multimodal, same trick answer generation uses.

## Non-goals

- No completeness scoring (did the answer include everything the sources
  contain?) — that needs reference answers (approach B, deferred; may be
  added later selectively for failing cases).
- No changes to the answer generation path (`generate_answer` stays as is).
- No automated gate in CI — this is a report, not a test gate.
- No re-ingestion, no index mutation; read-only scroll/search like the
  retrieval measurement.

## Anti-goals (failure modes to avoid)

- A judge parse failure or provider failure must produce an explicit
  `judge_error` / `answer_error` row — never crash the run, never count a
  broken run as 0% or 100%.
- The judge must not see information the answer model did not have: it gets
  exactly the top-5 contexts (and their image bytes), nothing else —
  otherwise "unfaithful" verdicts would be unfair.
- Judge verdicts are advisory: the report shows the judge's `problem` note
  per failing case so the human audits the judge, not just the system.
  AI proposes, the human reads the report.
- No per-run randomness added: judge temperature 0; the known provider
  nondeterminism is a stated limit of the measurement.

## Approaches considered

1. **Source-grounded LLM judge over the golden set (CHOSEN).** Reuses the
   27 approved cases as-is; no new human work; catches hallucination and
   fake citations — the dominant failure modes. Weakness: cannot detect
   answers that under-report (omissions) — accepted for v1.
2. **Reference answers per case (deferred).** Human writes expected
   answers/facts; judge compares. Stronger (catches omissions) but 27
   hand-written references that go stale on re-ingest. Kept as a selective
   follow-up for cases that fail under approach 1.
3. **Heuristic-only checks (rejected).** Regex-only citation validation
   (does [Nguồn 2] exist in context) without an LLM judge: cheap but cannot
   judge faithfulness of the prose, which is the point.

## Decided

- Case source: `data/golden_set.jsonl` (the same approved 27 cases);
  the answer eval adds NO new fields to golden cases.
- Scoring row per case: `{"id", "answer_ok": bool, "faithful", "citations_ok",
  "relevant", "problem": str}` plus bookkeeping (`error` for provider/parse
  failures, `answer` excerpt for the report table).
- Aggregate: `cases`, `faithful_rate`, `citations_ok_rate`,
  `relevant_rate`, `answer_ok_rate` (all three criteria true), plus
  `errors` list — mirroring the retrieval report's shape.
- The judge is `gemini-3.8-flash`, temperature 0, JSON-mode prompt
  (build_judge_prompt returns the instruction + question + answer +
  numbered sources; parse_verdict reads the JSON, and any malformed or
  missing JSON becomes a `judge_error` row).
- The script reuses the production search wiring exactly like
  `scripts/measure_retrieval.py` (translate_fn, rerank_fn, same client
  factory), then calls the real `generate_answer`. `--top-k` (default 10,
  answer consumes top 5), `--delay` (default 0; docs will recommend
  `--delay 5` for Jina rate limits), `--golden-set`, `--out`.
- Report: `docs/superpowers/evaluations/YYYY-MM-DD-answer-baseline.md`,
  same structure as the retrieval report (title, date, aggregate, per-case
  table, errors). The per-case table shows id, question excerpt, the three
  criteria, and the judge's problem note (truncated).

## Builder-check resolutions (executor's calls, for the approver to review)

1. **Error rows and the aggregate denominators.** An `answer_error` (the
   answer model failed after retries) counts as a failed case in the rates —
   the user received an apology, which is a real failure of the layer under
   test, mirroring how the retrieval report counts errored cases as misses.
   A `judge_error` is NOT the system's fault: it is excluded from the rates
   (denominator = judged cases, shown as `judged` next to `cases`), and
   listed in the report's errors block. Rationale: headline numbers must
   measure the system, not the measurement tool; a judge outage must not
   swing the baseline.
2. **Citation parsing is mechanical sanity only, display-only.**
   `parse_citations` flags out-of-range citations (e.g. [Nguồn 7] with 5
   sources) and answers that make claims with no citation at all; flags go
   in the report next to the case and never change any score. `citations_ok`
   remains a judge verdict alone — approach 3 (regex-only scoring) stays
   rejected; the parser just makes fake citations visible at a glance.
3. **A refusal ("tài liệu không đủ thông tin…") scores `relevant = false`.**
   Every golden question was generated from the corpus, so the answer exists
   by construction; given retrieval measured 1.000, a refusal is the answer
   layer failing to surface it. Stated limit: if cases whose answer is
   genuinely absent are ever added (a `kind: "unanswerable"` extension),
   refusal scoring for them must be defined then — out of scope here.

## Left to the builder

- Exact judge prompt wording (Vietnamese, mirroring the answer system
  instruction style) and the JSON schema of its reply.
- Citation parsing details (`[Nguồn X]` regex; what counts as a citation
  when the model writes variant forms).
- Whether the judge attaches image bytes via the existing `_image_parts`
  helper or a copy (the helper is private to app.search.answer — reuse vs
  extract is the builder's call, no behavior change).

## Human's role in the loop

1. Run `scripts/measure_answers.py --delay 5` (or the executor runs it).
2. Read the report together: aggregate rates + the `problem` notes of every
   case that failed any criterion.
3. Decide whether the baseline is acceptable and what to change next
   (answer prompt, citation format, context assembly).
