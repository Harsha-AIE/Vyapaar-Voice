"""Shared configuration. Real environment variables win over .env files.
Search order for .env: backend/.env, then project-root .env. Secrets are never logged or returned."""
import os
from dataclasses import dataclass
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
LANGS = ("en", "hi", "te", "ta", "kn")
BCP47 = {"en": "en-IN", "hi": "hi-IN", "te": "te-IN", "ta": "ta-IN", "kn": "kn-IN"}
FROM_BCP47 = {v: k for k, v in BCP47.items()}

def load_env_files() -> None:
    for p in (BACKEND_DIR / ".env", BACKEND_DIR.parent / ".env"):
        if not p.is_file():
            continue
        for line in p.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, _, v = line.partition("=")
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))

load_env_files()

@dataclass(frozen=True)
class Settings:
    app_env: str
    sarvam_api_key: str
    sarvam_stt_model: str
    sarvam_stt_mode: str
    sarvam_tts_model: str
    sarvam_tts_speaker: str
    sarvam_tts_codec: str
    groq_api_key: str
    groq_model: str
    request_timeout: float
    cors_origins: list[str]
    max_audio_bytes: int

    def tts_speaker_for(self, lang: str) -> str:
        return os.environ.get(f"SARVAM_TTS_SPEAKER_{lang.upper()}", "") or self.sarvam_tts_speaker

def get_settings() -> Settings:
    e = os.environ.get
    return Settings(
        app_env=e("APP_ENV", "development"),
        sarvam_api_key=e("SARVAM_API_KEY", ""),
        sarvam_stt_model=e("SARVAM_STT_MODEL", "saaras:v4"),
        sarvam_stt_mode=e("SARVAM_STT_MODE", "transcribe"),
        sarvam_tts_model=e("SARVAM_TTS_MODEL", "bulbul:v4-flash"),
        sarvam_tts_speaker=e("SARVAM_TTS_SPEAKER", ""),
        sarvam_tts_codec=e("SARVAM_TTS_CODEC", "mp3"),
        groq_api_key=e("GROQ_API_KEY", ""),
        groq_model=e("GROQ_MODEL", ""),
        request_timeout=float(e("REQUEST_TIMEOUT_SECONDS", "30")),
        cors_origins=[o.strip() for o in e("CORS_ORIGINS", "http://localhost:5173").split(",") if o.strip()],
        max_audio_bytes=int(e("MAX_AUDIO_BYTES", str(5 * 1024 * 1024))),
    )
