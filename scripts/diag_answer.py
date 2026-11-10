"""Diagnose answer generation: call generate_answer with the real Gemini client."""
import sys
import traceback

from app.search.answer import generate_answer


class R:
    payload = {"filename": "test.pdf", "text": "LLM providers can be broadly categorized into proprietary and open source companies."}
    rrf_score = 0.9
    snippet = "LLM providers can be broadly categorized into proprietary and open source companies."


try:
    result = generate_answer("What are the main differences between LLM providers?", [R()])
    print("ANSWER OK:", result.answer[:300])
except Exception:
    traceback.print_exc()

sys.exit(0)
