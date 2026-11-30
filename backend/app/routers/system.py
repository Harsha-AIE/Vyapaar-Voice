from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.config import get_settings
from app.deps import get_db
from app.services import groq_client
from app.services.errors import HEALTH, ProviderError

router = APIRouter()

@router.get("/health")
def health(db: Session = Depends(get_db)):
    try: db.execute(select(1)); return {"status": "ok", "database": True}
    except Exception: raise HTTPException(503, "database unavailable")

def _status(name: str, configured: bool) -> dict:
    if not configured: return {"status": "not_configured"}
    h = HEALTH.get(name); return {"status": h["status"]} if h else {"status": "configured_unverified"}

@router.get("/ready")
async def ready(verify: bool = False, db: Session = Depends(get_db)):
    """Status reflects real calls only. verify=true additionally pings Groq's model list; Sarvam stays
    configured_unverified until a real STT/TTS call succeeds. No secrets are ever returned."""
    s = get_settings()
    if verify and s.groq_api_key and s.groq_model:
        try: await groq_client.verify()
        except ProviderError: pass
    out = {"database": {"status": "ok"}, "speech_to_text": _status("sarvam_stt", bool(s.sarvam_api_key)),
           "text_to_speech": _status("sarvam_tts", bool(s.sarvam_api_key)), "llm": _status("groq", bool(s.groq_api_key and s.groq_model))}
    if s.groq_api_key and not s.groq_model: out["llm"] = {"status": "not_configured", "detail": "GROQ_MODEL is not set"}
    try: db.execute(select(1))
    except Exception: out["database"] = {"status": "unavailable"}
    return out
