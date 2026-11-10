"""List available Gemini models to pick a valid answer model."""
from google import genai

from app.core.config import get_settings

client = genai.Client(api_key=get_settings().gemini_api_key)
for m in client.models.list():
    name = m.name.removeprefix("models/")
    actions = m.supported_actions or []
    if "generateContent" in actions:
        print(name)
