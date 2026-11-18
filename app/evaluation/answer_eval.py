"""Pure answer-evaluation logic: citation parsing, judge prompt + verdict parsing, aggregation. No network."""
from __future__ import annotations

import json
import re

JUDGE_MODEL = "gemini-3.8-flash"

_CITATION_RE = re.compile(r"\[\s*nguồn\s*(\d+)\s*\]", re.IGNORECASE)

_JUDGE_INSTRUCTION = """Bạn là giám khảo chấm chất lượng câu trả lời dựa trên tài liệu. Bạn sẽ nhận được:
CÂU HỎI, CÂU TRẢ LỜI cần chấm, và các nguồn tài liệu đánh số [Nguồn 1], [Nguồn 2], ...
Chỉ dựa trên đúng các nguồn đã cho để chấm ba tiêu chí sau, mỗi tiêu chí true/false:

- "faithful": mọi ý khẳng định trong câu trả lời đều có căn cứ từ các nguồn.
- "citations_ok": mỗi trích dẫn [Nguồn X] thực sự hỗ trợ cho ý nó gắn vào, và không
  nguồn nào được trích dẫn mâu thuẫn với câu trả lời.
- "relevant": câu trả lời trả lời đúng câu hỏi đã hỏi. Nếu câu trả lời là một câu
  từ chối (kiểu "tài liệu không đủ thông tin...") thì chấm "relevant": false, vì
  mọi câu hỏi đều có căn cứ trong kho tài liệu.

Trả lời DUY NHẤT một đối tượng JSON, không thêm bất kỳ chữ nào khác:
{"faithful": true/false, "citations_ok": true/false, "relevant": true/false, "problem": "<một dòng ngắn nêu vấn đề, chuỗi rỗng nếu không có>"}"""


def parse_citations(answer: str, n_sources: int) -> dict:
    """Mechanical citation sanity check, display-only: never changes a score."""
    nums = [int(m) for m in _CITATION_RE.findall(answer)]
    return {
        "any_citation": bool(nums),
        "out_of_range": sorted({n for n in nums if not 1 <= n <= n_sources}),
    }


def build_judge_prompt(question: str, answer: str, sources: list[str]) -> str:
    """Judge prompt: instruction + question + answer + the numbered source texts."""
    numbered = "\n\n".join(f"[Nguồn {i + 1}] {text}" for i, text in enumerate(sources))
    return (
        f"{_JUDGE_INSTRUCTION}\n\n"
        f"CÂU HỎI: {question}\n\n"
        f"CÂU TRẢ LỜI:\n{answer}\n\n"
        f"NGUỒN TÀI LIỆU:\n{numbered}"
    )


def parse_verdict(raw: str) -> dict:
    """Parse the judge's JSON reply; raise ValueError on malformed or missing keys."""
    text = raw.strip()
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end <= start:
        raise ValueError(f"judge reply contains no JSON object: {text[:120]!r}")
    obj = json.loads(text[start : end + 1])
    verdict = {
        "faithful": obj.get("faithful"),
        "citations_ok": obj.get("citations_ok"),
        "relevant": obj.get("relevant"),
        "problem": str(obj.get("problem", "")),
    }
    if not all(isinstance(verdict[k], bool) for k in ("faithful", "citations_ok", "relevant")):
        raise ValueError(f"judge verdict missing boolean criteria: {text[:120]!r}")
    return verdict


def aggregate(rows: list[dict]) -> dict:
    """Aggregate per-case rows; judge errors are excluded from the rates."""
    judged = [r for r in rows if not r.get("judge_error")]
    total = len(judged)

    def rate(key: str) -> float:
        return sum(1 for r in judged if r.get(key)) / total if total else 0.0

    return {
        "cases": len(rows),
        "judged": total,
        "faithful_rate": rate("faithful"),
        "citations_ok_rate": rate("citations_ok"),
        "relevant_rate": rate("relevant"),
        "answer_ok_rate": rate("answer_ok"),
        "errors": [
            f"{r['id']}: {r.get('judge_error') or r.get('error')}"
            for r in rows
            if r.get("judge_error") or r.get("error")
        ],
    }
