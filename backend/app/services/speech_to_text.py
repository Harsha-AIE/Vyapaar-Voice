"""Sarvam speech-to-text (POST https://api.sarvam.ai/speech-to-text, multipart; REST limit 30 s)."""
from dataclasses import dataclass
from app.config import FROM_BCP47, BCP47, get_settings
from .errors import ProviderError
from .http import send

URL = "https://api.sarvam.ai/speech-to-text"
# Formats listed in Sarvam's REST docs; browsers produce webm/ogg (Chrome/Firefox) or mp4 (Safari).
ALLOWED = {"audio/webm", "video/webm", "audio/ogg", "audio/opus", "audio/mp4", "audio/m4a", "audio/x-m4a", "audio/mpeg",
           "audio/mp3", "audio/wav", "audio/x-wav", "audio/wave", "audio/aac", "audio/flac", "audio/x-flac"}

@dataclass
class STTResult:
    text: str
    language: str | None  # app code (en/hi/te/ta/kn) when recognised

async def transcribe(data: bytes, filename: str, content_type: str, language: str | None = None) -> STTResult:
    s = get_settings()
    if not s.sarvam_api_key:
        raise ProviderError("sarvam_stt", "not_configured", "SARVAM_API_KEY is not set")
    if not data:
        raise ProviderError("sarvam_stt", "bad_audio", "empty upload")
    if len(data) > s.max_audio_bytes:
        raise ProviderError("sarvam_stt", "bad_audio", "audio too large")
    base = (content_type or "").split(";")[0].strip().lower()
    if base not in ALLOWED:
        raise ProviderError("sarvam_stt", "bad_audio", f"unsupported audio type '{base}'")
    form = {"model": s.sarvam_stt_model, "mode": s.sarvam_stt_mode}
    if language in BCP47:  # callers pass None for auto-detect (code-mixed speech)
        form["language_code"] = BCP47[language]
    r = await send("sarvam_stt", "POST", URL, timeout=s.request_timeout,
                   headers={"api-subscription-key": s.sarvam_api_key}, data=form, files={"file": (filename or "audio", data, base)})
    try:
        j = r.json()
    except ValueError:
        raise ProviderError("sarvam_stt", "server", "non-JSON response")
    text = (j.get("transcript") or "").strip() if isinstance(j, dict) else ""
    if not text:
        raise ProviderError("sarvam_stt", "empty", "no speech recognised")
    return STTResult(text=text, language=FROM_BCP47.get(j.get("language_code") or ""))
