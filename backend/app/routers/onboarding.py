"""Unauthenticated, rate-limited helpers so a new user can choose a language and say the shop name by voice before an account exists.
Nothing here touches financial data; the account itself is created by /auth/register."""
import re
from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile
from pydantic import BaseModel
from app import ratelimit
from app.config import LANGS, get_settings
from app.parser import LANG_WORDS, tokens
from app.routers._common import STT_CODE, http_status
from app.services import audio_store, intent_engine, speech_to_text, text_to_speech
from app.services.errors import ProviderError
from app.services.localization import msg

router = APIRouter()
_LEAD = re.compile(r"^\s*(?:my\s+)?(?:(?:shop|store|business|dukaan|dukan)\s+)?(?:name\s+)?(?:is\s+)?(?:called\s+|named\s+)?", re.I)

def _guard(request: Request):
    ip = request.client.host if request.client else "?"
    if ratelimit.onboarding_hits.blocked(ip): raise HTTPException(429, "too many requests")
    ratelimit.onboarding_hits.hit(ip)

async def _speak(text: str, lang: str) -> tuple[str | None, str | None]:
    try:
        t = await text_to_speech.synthesize(text, lang)
        return f"/api/v1/audio/{audio_store.put(t.audio, t.mime, None)}", None
    except ProviderError as e: return None, e.kind

def clean_name(raw: str | None) -> str | None:
    if not raw: return None
    n = _LEAD.sub("", raw.strip()).strip(" .,!?;:।\"'")
    n = " ".join(n.split())[:60]
    return n if any(c.isalpha() for c in n) and not any(ord(c) < 32 for c in n) else None

class PromptIn(BaseModel):
    step: str            # language | name | name_confirm | welcome
    language: str = "en"
    name: str | None = None

@router.post("/onboarding/prompt")
async def prompt(body: PromptIn, request: Request):
    _guard(request)
    if body.language not in LANGS: raise HTTPException(400, "unsupported language")
    key = {"language": "onb_ask_language", "name": "onb_ask_name", "name_confirm": "onb_name_heard", "welcome": "onb_welcome"}.get(body.step)
    if not key: raise HTTPException(400, "unknown step")
    if key in ("onb_name_heard", "onb_welcome"):
        n = clean_name(body.name)
        if not n: raise HTTPException(400, "name required")
        text = msg(key, body.language, name=n)
    else: text = msg(key, body.language)
    url, err = await _speak(text, body.language)
    return {"assistant_text": text, "audio_url": url, "tts_error": err}

@router.post("/onboarding/listen")
async def listen(request: Request, step: str = Form(...), language: str = Form("en"), audio: UploadFile = File(...)):
    _guard(request)
    if step not in ("language", "name") or language not in LANGS: raise HTTPException(400, "bad step or language")
    data = await audio.read(get_settings().max_audio_bytes + 1)
    try: r = await speech_to_text.transcribe(data, audio.filename or "audio", audio.content_type or "", None)
    except ProviderError as e:
        return {"error": STT_CODE.get(e.kind, "stt_failed"), "transcript": None, "assistant_text": msg("stt_empty" if e.kind == "empty" else "stt_unavailable", language), "http": http_status(e)}
    text = r.text
    if step == "language":
        lang = next((LANG_WORDS[w] for w in tokens(text) if w in LANG_WORDS), None)
        if not lang:
            und = await intent_engine.understand(text, language, None)
            lang = und.parsed.lang if und.parsed.intent == "CHANGE_LANGUAGE" else None
        if lang not in LANGS:
            return {"error": "language_not_understood", "transcript": text, "language": None, "assistant_text": msg("onb_lang_retry", language)}
        return {"error": None, "transcript": text, "language": lang, "assistant_text": msg("lang_changed", lang)}
    und = await intent_engine.understand(text, language, None)
    name = clean_name(und.parsed.business if und.parsed.intent == "ONBOARDING" else None) or clean_name(text)
    if not name: return {"error": "name_not_understood", "transcript": text, "business_name": None, "assistant_text": msg("onb_name_retry", language)}
    return {"error": None, "transcript": text, "business_name": name, "assistant_text": msg("onb_name_heard", language, name=name)}
