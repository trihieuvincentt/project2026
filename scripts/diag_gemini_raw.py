"""Diagnose the raw Gemini generate_content call to surface the real exception."""
import traceback

from google import genai
from google.genai import types

from app.core.config import get_settings

settings = get_settings()
print("key prefix:", settings.gemini_api_key[:6] + "...")

client = genai.Client(api_key=settings.gemini_api_key)
try:
    response = client.models.generate_content(
        model="gemini-3.8-flash",
        contents=[
            types.Content(
                role="user",
                parts=[
                    types.Part.from_text(
                        text="Câu hỏi: What are the main differences between LLM providers?\n\nTài liệu tham khảo:\n[Nguồn 1] LLM providers can be broadly categorized into proprietary and open source companies.\n\nTrả lời ngắn gọn."
                    )
                ],
            )
        ],
        config=types.GenerateContentConfig(temperature=0.3),
    )
    print("RAW OK:", (response.text or "")[:300])
except Exception:
    traceback.print_exc()
