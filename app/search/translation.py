"""Translation helper: Vietnamese query → English translation."""
from __future__ import annotations

from google import genai
from google.genai import types


def translate_query_to_english(query: str, language: str, client=None) -> str | None:
    """Translate a Vietnamese query to English using Gemini.

    Returns None for English/unknown queries, or if translation fails/times out.
    Never translates document contents.
    """
    if language in ("en", "unknown"):
        return None

    if client is None:
        from app.core.config import get_settings

        settings = get_settings()
        client = genai.Client(api_key=settings.gemini_api_key)

    try:
        response = client.models.generate_content(
            model="gemini-2.0-flash",
            contents=[query],
            config=types.GenerateContentConfig(
                temperature=0,
                system_instruction="Translate this query to English. Output only the translation, no answer.",
            ),
        )
        text = response.text.strip()
        if not text:
            return None
        return text
    except Exception:  # noqa: BLE001
        return None