import uuid
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session
from app import conversation as C
from app.config import LANGS, get_settings
from app.db import TurnLog, User, VoiceSession
from app.deps import current_user, get_db, optional_user
from app.routers._common import STT_CODE, http_status
from app.services import audio_store, intent_engine, speech_to_text, text_to_speech
from app.services.errors import ProviderError
from app.services.localization import msg

router = APIRouter()

_STATE = {"IDLE": "idle", "CLARIFICATION_REQUIRED": "asking_missing_info", "AWAITING_CONFIRMATION": "awaiting_confirmation", "COMPLETED": "success", "CANCELLED": "idle", "ERROR": "error"}
_INTENT = {"RECORD_SALE": "record_sale", "RECORD_EXPENSE": "add_expense", "RECORD_PAYMENT": "record_payment", "GET_SUMMARY": "business_summary", "GET_DAILY_SUMMARY": "business_summary",
           "GET_REPEAT_CUSTOMERS": "customer_query", "GET_CUSTOMER_BALANCE": "customer_query", "STOCK_PURCHASE": "inventory", "ADD_PRODUCT": "inventory",
           "GET_PRICE": "inventory", "SET_PRICE": "inventory", "STOCK_BATCH": "inventory", "BUSINESS_QUERY": "business_summary", "GET_INVENTORY": "inventory", "GET_LOW_STOCK": "inventory", "PREPARE_REMINDER": "reminder", "UNKNOWN": "unknown"}

def rup(p: int) -> float: return p / 100

def preview(p: dict | None):
    if not p: return None
    k = p["kind"]
    if k == "sale": return {"type": "sale", "amount": rup(p["total"]) if p.get("total") is not None else None, "amountReceived": rup(p["received"]) if p.get("received") is not None else None, "customerName": p.get("customer"), "note": p.get("description"), "missingFields": [f for f, key in (("amount", "total"), ("amountReceived", "received")) if p.get(key) is None]}
    if k == "expense": return {"type": "expense", "amount": rup(p["amount"]) if p.get("amount") is not None else None, "note": p.get("description"), "missingFields": [] if p.get("amount") is not None else ["amount"]}
    if k == "payment": return {"type": "customer_payment", "amount": rup(p["amount"]) if p.get("amount") is not None else None, "customerName": p.get("customer"), "missingFields": [] if p.get("amount") is not None else ["amount"]}
    if k == "edit_expense": return {"type": "expense", "amount": rup(p["new"]) if p.get("new") is not None else None, "note": p["label"], "missingFields": []}
    if k == "stock_purchase": return {"type": "expense", "amount": rup(p["cost"]) if p.get("cost") is not None else None, "note": p.get("product"), "missingFields": [f for f, key in (("product", "product"), ("quantity", "qty"), ("amount", "cost")) if p.get(key) in (None, "")]}
    if k == "stock_batch": return {"type":"expense","amount":rup(p["cost"]),"note": "; ".join(i["name"] for i in p["items"]),"missingFields":[]}
    if k in ("product_add", "price_set"): return None
    return {"type": {"sale": "sale", "expense": "expense", "payment": "customer_payment"}[p["txn_type"]], "amount": rup(p["amount"]), "note": p["label"], "missingFields": []}

def _own_session(db: Session, sid: str, u: User) -> VoiceSession:
    s = db.get(VoiceSession, sid)
    if not s or s.business_id != u.business_id: raise HTTPException(404, "session not found")
    return s

@router.post("/voice/sessions")
def start(language: str = "en", u: User = Depends(current_user), db: Session = Depends(get_db)):
    return {"session_id": C.new_session(db, u.business_id, language).id}

@router.get("/voice/sessions/{sid}")
def session_state(sid: str, u: User = Depends(current_user), db: Session = Depends(get_db)):
    """Lets the client resume an interrupted conversation (e.g. after a reload) without re-executing anything."""
    s = _own_session(db, sid, u); d = C.describe(s)
    return {"session_id": s.id, "state": _STATE.get(d["state"], "idle"), "language": s.language, "assistant_text": d["assistant_text"],
            "requires_confirmation": d["state"] == "AWAITING_CONFIRMATION", "transaction_preview": preview(d["preview"]), "expired": d["expired"]}

@router.post("/voice/sessions/{sid}/cancel")
def cancel(sid: str, u: User = Depends(current_user), db: Session = Depends(get_db)):
    s = _own_session(db, sid, u); s.pending_transaction = None; s.current_state = "CANCELLED"; db.commit()
    return {"state": "idle", "cancelled": True}

@router.post("/voice/sessions/{sid}/turn")
async def turn(sid: str, request_id: str = Form(...), language: str = Form(""), text_hint: str = Form(""), control: str = Form(""),
               audio: UploadFile | None = File(None), u: User = Depends(current_user), db: Session = Depends(get_db)):
    session = _own_session(db, sid, u); biz = u.business_id
    if control not in ("", "confirm", "cancel", "correct"): raise HTTPException(400, "bad control")
    if len(request_id) > 80: raise HTTPException(400, "request_id too long")
    cached = db.scalar(select(TurnLog).where(TurnLog.session_id == sid, TurnLog.request_id == request_id))
    if cached: return cached.response          # network retry: replay, never re-execute
    lang = language if language in LANGS else session.language
    base = {"session_id": sid, "turn_id": uuid.uuid4().hex, "detected_language": lang, "audio_url": None, "transcript": None,
            "input_source": None, "understanding": None, "speech_source": None, "ui_action": None, "tts_error": None}
    transcript, source, detected = None, None, None
    if control: source = "control"
    elif audio is not None:
        data = await audio.read(get_settings().max_audio_bytes + 1)
        try: r = await speech_to_text.transcribe(data, audio.filename or "audio", audio.content_type or "", None)
        except ProviderError as e:
            return {**base, "state": "error", "intent": None, "assistant_text": msg("stt_key_missing" if e.kind == "not_configured" else "stt_empty" if e.kind == "empty" else "stt_unavailable", lang), "requires_confirmation": False,
                    "transaction_preview": None, "committed_transaction_id": None, "error": STT_CODE.get(e.kind, "stt_failed")}
        transcript, source, detected = r.text, "stt", r.language
    elif text_hint.strip(): transcript, source = text_hint.strip(), "text_hint"   # explicit typed command; never a fallback for failed audio
    else: raise HTTPException(400, "send audio, text_hint or control")
    pending = session.pending_transaction; und = None
    if not control:
        und = await intent_engine.understand(transcript, lang, ({"kind": pending["kind"], "asking": pending.get("asking")} if pending else None),
                                             awaiting_slot=bool(pending and session.current_state == "CLARIFICATION_REQUIRED"))
    try: r = C.handle(db, sid, transcript or "", und.parsed if und else None, control or None, lang)
    except KeyError: raise HTTPException(404, "session not found")
    audio_url, tts_error, speech_source = None, None, None
    try:
        tts = await text_to_speech.synthesize(r["assistant_text"], r["language"])
        audio_url, speech_source = f"/api/v1/audio/{audio_store.put(tts.audio, tts.mime, biz)}", "sarvam"
    except ProviderError as e: tts_error = e.kind     # any commit already happened; the client may retry speech only
    resp = {**base, "detected_language": detected or r["language"], "transcript": transcript, "input_source": source, "understanding": und.source if und else None,
            "state": _STATE.get(r["state"], "idle"), "intent": _INTENT.get(r["intent"] or "UNKNOWN"), "assistant_text": r["assistant_text"],
            "requires_confirmation": r["requires_confirmation"], "transaction_preview": preview(r["transaction_preview"]), "committed_transaction_id": r["committed_transaction_id"],
            "error": r["error"], "ui_action": r["ui_action"], "audio_url": audio_url, "speech_source": speech_source, "tts_error": tts_error}
    if und and und.note: resp["understanding_note"] = und.note
    db.add(TurnLog(session_id=sid, request_id=request_id, response=resp)); db.commit()
    return resp

@router.get("/audio/{aid}")
def audio_file(aid: str, u: User | None = Depends(optional_user)):
    item = audio_store.get(aid, u.business_id if u else None)
    if not item: raise HTTPException(404, "audio expired")
    return Response(item[0], media_type=item[1], headers={"Cache-Control": "no-store"})

class SynthBody(BaseModel):
    text: str
    language: str = "en"

@router.post("/speech/synthesize")
async def synthesize(body: SynthBody, u: User = Depends(current_user)):
    """Re-speak text (e.g. replay after a TTS failure). Never touches financial records."""
    if body.language not in LANGS: raise HTTPException(400, "unsupported language")
    try: r = await text_to_speech.synthesize(body.text, body.language)
    except ProviderError as e: raise HTTPException(http_status(e), {"error": f"tts_{e.kind}", "message": e.message})
    return {"audio_url": f"/api/v1/audio/{audio_store.put(r.audio, r.mime, u.business_id)}"}

@router.post("/speech/transcribe")
async def transcribe(audio: UploadFile = File(...), language: str = Form(""), u: User = Depends(current_user)):
    data = await audio.read(get_settings().max_audio_bytes + 1)
    try: r = await speech_to_text.transcribe(data, audio.filename or "audio", audio.content_type or "", language if language in LANGS else None)
    except ProviderError as e: raise HTTPException(http_status(e), {"error": f"stt_{e.kind}", "message": e.message})
    return {"transcript": r.text, "language": r.language}
