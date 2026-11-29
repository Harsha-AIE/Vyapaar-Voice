"""Groq chat completions (OpenAI-compatible wire format) in JSON mode. Model comes from GROQ_MODEL only."""
import json, re
from app.config import get_settings
from .errors import ProviderError
from .http import send

BASE = "https://api.groq.com/openai/v1"

def _headers(key: str) -> dict:
    return {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}

async def chat_json(messages: list[dict]) -> dict:
    s = get_settings()
    if not s.groq_api_key or not s.groq_model:
        raise ProviderError("groq", "not_configured", "GROQ_API_KEY and GROQ_MODEL must both be set")
    body = {"model": s.groq_model, "messages": messages, "temperature": 0, "max_tokens": 700,
            "response_format": {"type": "json_object"}}
    r = await send("groq", "POST", f"{BASE}/chat/completions", timeout=s.request_timeout, headers=_headers(s.groq_api_key), json=body)
    try:
        content = r.json()["choices"][0]["message"]["content"]
        content = re.sub(r"<think>.*?</think>", "", content, flags=re.S).strip()
        obj = json.loads(content)
    except (ValueError, KeyError, IndexError, TypeError):
        raise ProviderError("groq", "invalid_output", "model did not return a JSON object")
    if not isinstance(obj, dict):
        raise ProviderError("groq", "invalid_output", "model returned non-object JSON")
    return obj

async def verify() -> None:
    """Cheap credential/connectivity check (GET /models); also confirms GROQ_MODEL is listed."""
    s = get_settings()
    if not s.groq_api_key:
        raise ProviderError("groq", "not_configured", "GROQ_API_KEY is not set")
    r = await send("groq", "GET", f"{BASE}/models", timeout=s.request_timeout, headers=_headers(s.groq_api_key))
    ids = {m.get("id") for m in r.json().get("data", [])}
    if not s.groq_model:
        raise ProviderError("groq", "not_configured", "GROQ_MODEL is not set")
    if s.groq_model not in ids:
        raise ProviderError("groq", "bad_request", f"model '{s.groq_model}' is not available to this key")
