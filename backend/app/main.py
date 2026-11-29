import uuid
from contextlib import asynccontextmanager
from datetime import timedelta
from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from . import conversation as C, finance as F
from .config import LANGS, get_settings
from .db import Customer, Expense, Payment, Sale, SessionLocal, TurnLog, VoiceSession, init_db
from .services import audio_store, groq_client, intent_engine, speech_to_text, text_to_speech
from .services.errors import HEALTH, ProviderError
from .services.localization import msg

BIZ = 1  # single-business prototype: auth + tenant isolation are NOT implemented (see IMPLEMENTATION_STATUS.md)

@asynccontextmanager
async def lifespan(_):
    init_db(); yield

app = FastAPI(title="VyaparVoice API", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=get_settings().cors_origins, allow_methods=["*"], allow_headers=["*"])

def get_db():
    with SessionLocal() as db: yield db

def rup(p: int) -> float: return p / 100

# ------------------------------------------------------------------ system
@app.get("/api/v1/health")
def health(db: Session = Depends(get_db)):
    try: db.execute(select(1)); return {"status": "ok", "database": True}
    except Exception: raise HTTPException(503, "database unavailable")

def _provider_status(name: str, configured: bool) -> dict:
    if not configured: return {"status": "not_configured"}
    h = HEALTH.get(name)
    return {"status": h["status"]} if h else {"status": "configured_unverified"}

@app.get("/api/v1/ready")
async def ready(verify: bool = False, db: Session = Depends(get_db)):
    """Provider status reflects real calls only. `verify=true` additionally pings Groq's model list (free); Sarvam has no
    free check, so it stays `configured_unverified` until a real STT/TTS call succeeds."""
    s = get_settings()
    if verify and s.groq_api_key and s.groq_model:
        try: await groq_client.verify()
        except ProviderError: pass  # recorded in HEALTH by the HTTP layer; bad_request (unknown model) handled below
    out = {"database": {"status": "ok"}, "speech_to_text": _provider_status("sarvam_stt", bool(s.sarvam_api_key)),
           "text_to_speech": _provider_status("sarvam_tts", bool(s.sarvam_api_key)),
           "llm": _provider_status("groq", bool(s.groq_api_key and s.groq_model))}
    if s.groq_api_key and not s.groq_model: out["llm"] = {"status": "not_configured", "detail": "GROQ_MODEL is not set"}
    try: db.execute(select(1))
    except Exception: out["database"] = {"status": "unavailable"}
    return out

# ------------------------------------------------------------------ data views
def _txns(db: Session, limit: int = 200) -> list[dict]:
    names = {c.id: c.name for c in db.scalars(select(Customer).where(Customer.business_id == BIZ))}
    out = []
    for s in db.scalars(select(Sale).where(Sale.business_id == BIZ, Sale.voided_at.is_(None))):
        paid = F.sale_paid(db, s.id)
        out.append({"id": f"sale:{s.id}", "type": "sale", "amount": rup(s.total_amount_paise), "amountReceived": rup(paid), "customerId": str(s.customer_id) if s.customer_id else None,
                    "customerName": names.get(s.customer_id), "note": s.description,
                    "paymentStatus": "paid" if paid >= s.total_amount_paise else ("partial" if paid else "credit"), "createdAt": s.created_at.isoformat()})
    for e in db.scalars(select(Expense).where(Expense.business_id == BIZ, Expense.voided_at.is_(None))):
        out.append({"id": f"expense:{e.id}", "type": "expense", "amount": rup(e.amount_paise), "note": e.description, "createdAt": e.created_at.isoformat()})
    for p in db.scalars(select(Payment).where(Payment.business_id == BIZ, Payment.voided_at.is_(None))):
        if p.idempotency_key.endswith(":p"): continue  # the initial payment belongs to its sale
        out.append({"id": f"payment:{p.id}", "type": "customer_payment", "amount": rup(p.amount_paise), "customerId": str(p.customer_id), "customerName": names.get(p.customer_id), "createdAt": p.created_at.isoformat()})
    return sorted(out, key=lambda x: x["createdAt"], reverse=True)[:limit]

def _customer(db: Session, c: Customer) -> dict:
    sales = list(db.scalars(select(Sale).where(Sale.customer_id == c.id, Sale.voided_at.is_(None)).order_by(Sale.transaction_date)))
    days = {s.transaction_date for s in sales}
    return {"id": str(c.id), "name": c.name, "totalPurchases": rup(sum(s.total_amount_paise for s in sales)), "visitCount": len(days),
            "outstandingBalance": rup(F.outstanding(db, c.id)), "lastVisit": sales[-1].transaction_date.isoformat() if sales else "", "isReturning": len(days) > 1}

@app.get("/api/v1/transactions")
def transactions(db: Session = Depends(get_db)): return _txns(db)

class EditBody(BaseModel):
    amount: float

@app.patch("/api/v1/transactions/{tid}")
def edit_transaction(tid: str, body: EditBody, db: Session = Depends(get_db)):
    kind, _, num = tid.partition(":")
    if kind != "expense" or not num.isdigit(): raise HTTPException(400, "only expenses can be edited")
    try: F.edit_expense(db, BIZ, int(num), round(body.amount * 100))
    except F.FinanceError as e: raise HTTPException(400, str(e))
    return {"id": tid, "amount": body.amount}

@app.post("/api/v1/transactions/{tid}/reverse")
def reverse_transaction(tid: str, db: Session = Depends(get_db)):
    kind, _, num = tid.partition(":")
    if not num.isdigit(): raise HTTPException(400, "bad transaction id")
    try: F.void_transaction(db, BIZ, kind, int(num))
    except F.FinanceError as e: raise HTTPException(409, str(e))
    return {"id": tid, "reversed": True}

@app.get("/api/v1/customers")
def customers(db: Session = Depends(get_db)):
    return [_customer(db, c) for c in db.scalars(select(Customer).where(Customer.business_id == BIZ).order_by(Customer.name))]

@app.get("/api/v1/customers/{cid}")
def customer(cid: int, db: Session = Depends(get_db)):
    c = db.get(Customer, cid)
    if not c or c.business_id != BIZ: raise HTTPException(404, "customer not found")
    return {**_customer(db, c), "transactions": [t for t in _txns(db) if t.get("customerId") == str(cid)]}

def _weekly(db: Session) -> list[dict]:
    t0 = F.today(); pts = []
    for i in range(6, -1, -1):
        d = t0 - timedelta(days=i); s = F.summary(db, BIZ, d, d)
        pts.append({"day": d.strftime("%a"), "sales": rup(s["sales_paise"]), "expenses": rup(s["expenses_paise"])})
    return pts

@app.get("/api/v1/dashboard")
def dashboard(db: Session = Depends(get_db)):
    d = F.summary(db, BIZ, *F.period("day")); w = F.summary(db, BIZ, *F.period("week"))
    return {"todaySales": rup(d["sales_paise"]), "todayMoneyReceived": rup(d["received_paise"]), "todayExpenses": rup(d["expenses_paise"]),
            "recordedCashSurplus": rup(d["recorded_cash_surplus_paise"]), "outstandingCredit": rup(d["outstanding_paise"]),
            "returningCustomers": w["repeat_customers"], "transactions": _txns(db, 10), "customers": customers(db), "weekly": _weekly(db)}

@app.get("/api/v1/reports/summary")
def report(kind: str = "week", db: Session = Depends(get_db)):
    try: start, end = F.period(kind)
    except F.FinanceError as e: raise HTTPException(400, str(e))
    d = F.summary(db, BIZ, start, end)
    uniq = db.scalar(select(func.count(func.distinct(Sale.customer_id))).where(Sale.business_id == BIZ, Sale.voided_at.is_(None), Sale.transaction_date.between(start, end)))
    return {"totalSales": rup(d["sales_paise"]), "totalReceived": rup(d["received_paise"]), "totalExpenses": rup(d["expenses_paise"]),
            "outstandingCredit": rup(d["outstanding_paise"]), "recordedCashSurplus": rup(d["recorded_cash_surplus_paise"]),
            "uniqueCustomers": uniq, "returningCustomers": d["repeat_customers"], "weekly": _weekly(db)}

# ------------------------------------------------------------------ voice
@app.post("/api/v1/voice/sessions")
def start(language: str = "en", db: Session = Depends(get_db)):
    return {"session_id": C.new_session(db, BIZ, language).id}

_STATE = {"IDLE": "idle", "CLARIFICATION_REQUIRED": "asking_missing_info", "AWAITING_CONFIRMATION": "awaiting_confirmation",
          "COMPLETED": "success", "CANCELLED": "idle", "ERROR": "error"}
_INTENT = {"RECORD_SALE": "record_sale", "RECORD_EXPENSE": "add_expense", "RECORD_PAYMENT": "record_payment", "GET_SUMMARY": "business_summary",
           "GET_DAILY_SUMMARY": "business_summary", "GET_REPEAT_CUSTOMERS": "customer_query", "GET_CUSTOMER_BALANCE": "customer_query", "UNKNOWN": "unknown"}

def _preview(p: dict | None):
    if not p: return None
    k = p["kind"]
    if k == "sale": return {"type": "sale", "amount": rup(p["total"]) if p.get("total") is not None else None, "amountReceived": rup(p["received"]) if p.get("received") is not None else None, "customerName": p.get("customer"), "note": p.get("description"), "missingFields": [f for f, key in (("amount", "total"), ("amountReceived", "received")) if p.get(key) is None]}
    if k == "expense": return {"type": "expense", "amount": rup(p["amount"]) if p.get("amount") is not None else None, "note": p.get("description"), "missingFields": [] if p.get("amount") is not None else ["amount"]}
    if k == "payment": return {"type": "customer_payment", "amount": rup(p["amount"]) if p.get("amount") is not None else None, "customerName": p.get("customer"), "missingFields": [] if p.get("amount") is not None else ["amount"]}
    if k == "edit_expense": return {"type": "expense", "amount": rup(p["new"]) if p.get("new") is not None else None, "note": p["label"], "missingFields": []}
    return {"type": {"sale": "sale", "expense": "expense", "payment": "customer_payment"}[p["txn_type"]], "amount": rup(p["amount"]), "note": p["label"], "missingFields": []}

_STT_MSG = {"empty": "stt_empty"}

@app.post("/api/v1/voice/sessions/{sid}/turn")
async def turn(sid: str, request_id: str = Form(...), language: str = Form(""), text_hint: str = Form(""), control: str = Form(""),
               audio: UploadFile | None = File(None), db: Session = Depends(get_db)):
    session = db.get(VoiceSession, sid)
    if not session: raise HTTPException(404, "session not found")
    if control not in ("", "confirm", "cancel", "correct"): raise HTTPException(400, "bad control")
    if len(request_id) > 80: raise HTTPException(400, "request_id too long")
    cached = db.scalar(select(TurnLog).where(TurnLog.session_id == sid, TurnLog.request_id == request_id))
    if cached: return cached.response          # network retry: replay, never re-execute
    lang = language if language in LANGS else session.language
    base = {"session_id": sid, "turn_id": uuid.uuid4().hex, "detected_language": lang, "audio_url": None, "transcript": None,
            "input_source": None, "understanding": None, "speech_source": None, "ui_action": None, "tts_error": None}

    transcript, source, detected = None, None, None
    if control:
        source = "control"
    elif audio is not None:
        data = await audio.read(get_settings().max_audio_bytes + 1)
        try:
            r = await speech_to_text.transcribe(data, audio.filename or "audio", audio.content_type or "", None)
        except ProviderError as e:
            key = _STT_MSG.get(e.kind, "stt_unavailable")
            code = {"empty": "stt_empty", "not_configured": "stt_not_configured", "bad_audio": "stt_bad_audio", "auth": "stt_auth", "rate_limited": "stt_rate_limited",
                    "timeout": "stt_timeout", "unreachable": "stt_unreachable"}.get(e.kind, "stt_failed")
            return {**base, "state": "error", "intent": None, "assistant_text": msg(key, lang), "requires_confirmation": False,
                    "transaction_preview": None, "committed_transaction_id": None, "error": code}
        transcript, source, detected = r.text, "stt", r.language
    elif text_hint.strip():
        transcript, source = text_hint.strip(), "text_hint"   # development/testing path; never a fallback for failed audio
    else:
        raise HTTPException(400, "send audio, text_hint or control")

    pending = session.pending_transaction
    und = None
    if not control:
        und = await intent_engine.understand(transcript, lang, ({"kind": pending["kind"], "asking": pending.get("asking")} if pending else None),
                                             awaiting_slot=bool(pending and session.current_state == "CLARIFICATION_REQUIRED"))
    try:
        r = C.handle(db, sid, transcript or "", und.parsed if und else None, control or None, lang)
    except KeyError: raise HTTPException(404, "session not found")

    audio_url, tts_error, speech_source = None, None, None
    try:
        tts = await text_to_speech.synthesize(r["assistant_text"], r["language"])
        audio_url, speech_source = f"/api/v1/audio/{audio_store.put(tts.audio, tts.mime)}", "sarvam"
    except ProviderError as e:
        tts_error = e.kind   # the transaction (if any) is already committed; the client may retry speech only
    resp = {**base, "detected_language": detected or r["language"], "transcript": transcript, "input_source": source,
            "understanding": und.source if und else None, "state": _STATE.get(r["state"], "idle"),
            "intent": _INTENT.get(r["intent"] or "UNKNOWN"), "assistant_text": r["assistant_text"], "requires_confirmation": r["requires_confirmation"],
            "transaction_preview": _preview(r["transaction_preview"]), "committed_transaction_id": r["committed_transaction_id"], "error": r["error"],
            "ui_action": r["ui_action"], "audio_url": audio_url, "speech_source": speech_source, "tts_error": tts_error}
    if und and und.note: resp["understanding_note"] = und.note
    db.add(TurnLog(session_id=sid, request_id=request_id, response=resp)); db.commit()
    return resp

@app.get("/api/v1/audio/{aid}")
def audio_file(aid: str):
    item = audio_store.get(aid)
    if not item: raise HTTPException(404, "audio expired")
    return Response(item[0], media_type=item[1], headers={"Cache-Control": "no-store"})

class SynthBody(BaseModel):
    text: str
    language: str = "en"

@app.post("/api/v1/speech/synthesize")
async def synthesize(body: SynthBody):
    """Re-speak text (e.g. replay after a TTS failure). Never touches financial records."""
    if body.language not in LANGS: raise HTTPException(400, "unsupported language")
    try: r = await text_to_speech.synthesize(body.text, body.language)
    except ProviderError as e: raise HTTPException(_http_status(e), {"error": f"tts_{e.kind}", "message": e.message})
    return {"audio_url": f"/api/v1/audio/{audio_store.put(r.audio, r.mime)}"}

@app.post("/api/v1/speech/transcribe")
async def transcribe(audio: UploadFile = File(...), language: str = Form("")):
    data = await audio.read(get_settings().max_audio_bytes + 1)
    try: r = await speech_to_text.transcribe(data, audio.filename or "audio", audio.content_type or "", language if language in LANGS else None)
    except ProviderError as e: raise HTTPException(_http_status(e), {"error": f"stt_{e.kind}", "message": e.message})
    return {"transcript": r.text, "language": r.language}

def _http_status(e: ProviderError) -> int:
    return {"not_configured": 503, "auth": 502, "rate_limited": 429, "timeout": 504, "unreachable": 502, "bad_audio": 400, "bad_request": 400, "empty": 422}.get(e.kind, 502)
