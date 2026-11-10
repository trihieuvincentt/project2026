"""Translation helper: Vietnamese query -> English translation."""
from __future__ import annotations

from google import genai
from google.genai import types

from app.core.retry import TransientError, with_retries

TRANSLATION_MODEL = "gemini-3.8-flash"  # gemini-2.0-flash retired by Google
TRANSLATION_ATTEMPTS = 2  # queries are latency-sensitive: one retry only


def translate_query_to_english(query: str, language: str, client=None) -> str | None:
    """Translate a Vietnamese query to English using Gemini.

    Returns None for English/unknown queries, or if translation fails/times out.
    Never translates document contents. Transient provider failures get one
    bounded retry; any final failure degrades to None (caller keeps the
    original query).
    """
    if language in ("en", "unknown"):
        return None

    if client is None:
        from app.core.config import get_settings

        settings = get_settings()
        client = genai.Client(api_key=settings.gemini_api_key)

    def call() -> str:
        try:
            response = client.models.generate_content(
                model=TRANSLATION_MODEL,
                contents=[query],
                config=types.GenerateContentConfig(
                    temperature=0,
                    system_instruction="Translate this query to English. Output only the translation, no answer.",
                ),
            )
        except TimeoutError as exc:
            raise TransientError(f"translation timeout: {exc}") from exc
        except ConnectionError as exc:
            raise TransientError(f"translation connection error: {exc}") from exc
        text = (response.text or "").strip()
        if not text:
            raise ValueError("empty translation")
        return text

    try:
        return with_retries(call, attempts=TRANSLATION_ATTEMPTS, base_delay=0.3)
    except Exception:  # noqa: BLE001 — degrade to original query
        return None