"""Sarvam text-to-speech (POST https://api.sarvam.ai/text-to-speech -> JSON with base64 audios[0])."""
import base64
from dataclasses import dataclass
from app.config import BCP47, get_settings
from .errors import ProviderError
from .http import send

URL = "https://api.sarvam.ai/text-to-speech"
MIME = {"mp3": "audio/mpeg", "wav": "audio/wav", "aac": "audio/aac", "flac": "audio/flac", "opus": "audio/ogg"}

@dataclass
class TTSResult:
    audio: bytes
    mime: str

async def synthesize(text: str, language: str) -> TTSResult:
    s = get_settings()
    if not s.sarvam_api_key:
        raise ProviderError("sarvam_tts", "not_configured", "SARVAM_API_KEY is not set")
    text = text.strip()
    if not text or len(text) > 2500:
        raise ProviderError("sarvam_tts", "bad_request", "text must be 1-2500 characters")
    codec = s.sarvam_tts_codec
    body = {"text": text, "language_code": BCP47.get(language, "en-IN"), "model": s.sarvam_tts_model, "output_audio_codec": codec}
    if codec == "mp3":
        body["speech_sample_rate"] = 24000
    speaker = s.tts_speaker_for(language)
    if speaker:  # omitted => Sarvam's default speaker for the chosen model
        body["speaker"] = speaker
    r = await send("sarvam_tts", "POST", URL, timeout=s.request_timeout,
                   headers={"api-subscription-key": s.sarvam_api_key, "Content-Type": "application/json"}, json=body)
    try:
        audio = base64.b64decode(r.json()["audios"][0])
    except (ValueError, KeyError, IndexError, TypeError):
        raise ProviderError("sarvam_tts", "server", "unexpected response shape")
    return TTSResult(audio=audio, mime=MIME.get(codec, "application/octet-stream"))
