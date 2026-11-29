import uuid
from contextlib import asynccontextmanager
from datetime import timedelta
from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from . import conversation as C, finance as F
from .db import Customer, Expense, Payment, PaymentAllocation, Sale, SessionLocal, init_db

BIZ = 1  # single-business prototype; auth + tenant isolation are still TODO (see IMPLEMENTATION_STATUS)
MAX_AUDIO = 5 * 1024 * 1024

@asynccontextmanager
async def lifespan(_):
    init_db(); yield

app = FastAPI(title="VyaparVoice API", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173"], allow_methods=["*"], allow_headers=["*"])

def get_db():
    with SessionLocal() as db: yield db

def rup(p: int) -> float: return p / 100

@app.get("/api/v1/health")
def health(): return {"status": "ok"}

@app.get("/api/v1/ready")
def ready():
    """Reports truthfully which AI services are configured. None are wired yet."""
    return {"database": True, "speech_to_text": False, "text_to_speech": False, "llm": False,
            "note": "STT/TTS/LLM providers are not implemented yet; text_hint + rule-based parser only."}

def _txns(db: Session, limit: int = 200) -> list[dict]:
    names = {c.id: c.name for c in db.scalars(select(Customer).where(Customer.business_id == BIZ))}
    out = []
    for s in db.scalars(select(Sale).where(Sale.business_id == BIZ)):
        paid = F.sale_paid(db, s.id)
        out.append({"id": f"sale:{s.id}", "type": "sale", "amount": rup(s.total_amount_paise), "amountReceived": rup(paid),
                    "customerName": names.get(s.customer_id), "note": s.description,
                    "paymentStatus": "paid" if paid >= s.total_amount_paise else ("partial" if paid else "credit"),
                    "createdAt": s.created_at.isoformat()})
    for e in db.scalars(select(Expense).where(Expense.business_id == BIZ)):
        out.append({"id": f"expense:{e.id}", "type": "expense", "amount": rup(e.amount_paise), "note": e.description, "createdAt": e.created_at.isoformat()})
    for p in db.scalars(select(Payment).where(Payment.business_id == BIZ)):
        if p.idempotency_key.endswith(":p"): continue  # initial payment is part of its sale
        out.append({"id": f"payment:{p.id}", "type": "customer_payment", "amount": rup(p.amount_paise), "customerName": names.get(p.customer_id), "createdAt": p.created_at.isoformat()})
    return sorted(out, key=lambda x: x["createdAt"], reverse=True)[:limit]

def _customer(db: Session, c: Customer) -> dict:
    sales = list(db.scalars(select(Sale).where(Sale.customer_id == c.id).order_by(Sale.transaction_date)))
    return {"id": str(c.id), "name": c.name, "totalPurchases": rup(sum(s.total_amount_paise for s in sales)), "visitCount": len({s.transaction_date for s in sales}),
            "outstandingBalance": rup(F.outstanding(db, c.id)), "lastVisit": sales[-1].transaction_date.isoformat() if sales else "",
            "isReturning": len({s.transaction_date for s in sales}) > 1}

@app.get("/api/v1/transactions")
def transactions(db: Session = Depends(get_db)): return _txns(db)

@app.get("/api/v1/customers")
def customers(db: Session = Depends(get_db)):
    return [_customer(db, c) for c in db.scalars(select(Customer).where(Customer.business_id == BIZ).order_by(Customer.name))]

@app.get("/api/v1/customers/{cid}")
def customer(cid: int, db: Session = Depends(get_db)):
    c = db.get(Customer, cid)
    if not c or c.business_id != BIZ: raise HTTPException(404, "customer not found")
    d = _customer(db, c)
    tx = [t for t in _txns(db) if t.get("customerName") == c.name]  # TODO: filter by customer_id once txn dicts carry it
    return {**d, "transactions": tx}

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
            "outstandingCredit": rup(d["outstanding_paise"]), "returningCustomers": w["repeat_customers"],
            "transactions": _txns(db, 10), "customers": customers(db), "weekly": _weekly(db)}

@app.get("/api/v1/reports/summary")
def report(kind: str = "week", db: Session = Depends(get_db)):
    try: start, end = F.period(kind)
    except F.FinanceError as e: raise HTTPException(400, str(e))
    d = F.summary(db, BIZ, start, end)
    uniq = db.scalar(select(func.count(func.distinct(Sale.customer_id))).where(Sale.business_id == BIZ, Sale.transaction_date.between(start, end)))
    return {"totalSales": rup(d["sales_paise"]), "totalReceived": rup(d["received_paise"]), "totalExpenses": rup(d["expenses_paise"]),
            "outstandingCredit": rup(d["outstanding_paise"]), "recordedCashSurplus": rup(d["recorded_cash_surplus_paise"]),
            "uniqueCustomers": uniq, "returningCustomers": d["repeat_customers"], "weekly": _weekly(db)}

@app.post("/api/v1/voice/sessions")
def start(language: str = "en", db: Session = Depends(get_db)):
    return {"session_id": C.new_session(db, BIZ, language).id}

_STATE = {"IDLE": "idle", "CLARIFICATION_REQUIRED": "asking_missing_info", "AWAITING_CONFIRMATION": "awaiting_confirmation",
          "COMPLETED": "success", "CANCELLED": "idle", "ERROR": "error"}
_INTENT = {"RECORD_SALE": "record_sale", "RECORD_EXPENSE": "add_expense", "RECORD_PAYMENT": "record_payment",
           "GET_DAILY_SUMMARY": "business_summary", "GET_REPEAT_CUSTOMERS": "customer_query", "UNKNOWN": "unknown"}

def _preview(p: dict | None):
    if not p: return None
    k = p["kind"]
    if k == "sale": return {"type": "sale", "amount": rup(p["total"]) if p.get("total") is not None else None, "amountReceived": rup(p["received"]) if p.get("received") is not None else None, "customerName": p.get("customer"), "note": p.get("description"), "missingFields": [f for f, key in (("amount", "total"), ("amountReceived", "received")) if p.get(key) is None]}
    if k == "expense": return {"type": "expense", "amount": rup(p["amount"]) if p.get("amount") is not None else None, "note": p.get("description"), "missingFields": [] if p.get("amount") is not None else ["amount"]}
    return {"type": "customer_payment", "amount": rup(p["amount"]), "customerName": p["customer"], "missingFields": []}

@app.post("/api/v1/voice/sessions/{sid}/turn")
async def turn(sid: str, request_id: str = Form(...), language: str = Form("en"), text_hint: str = Form(""), control: str = Form(""),
               audio: UploadFile | None = File(None), db: Session = Depends(get_db)):
    base = {"session_id": sid, "turn_id": uuid.uuid4().hex, "detected_language": language, "audio_url": None, "transcript": None}
    if control not in ("", "confirm", "cancel", "correct"): raise HTTPException(400, "bad control")
    if audio is not None and not text_hint and not control:
        data = await audio.read(MAX_AUDIO + 1)
        if len(data) > MAX_AUDIO: raise HTTPException(413, "audio too large")
        # No speech provider is implemented: say so instead of inventing a transcript.
        return {**base, "state": "error", "intent": None, "assistant_text": "Speech recognition is not configured on this server yet.",
                "requires_confirmation": False, "transaction_preview": None, "committed_transaction_id": None, "error": "stt_not_configured"}
    try: r = C.handle_text(db, sid, text_hint, request_id, control or None)
    except KeyError: raise HTTPException(404, "session not found")
    return {**base, "transcript": text_hint or None, "state": _STATE.get(r["state"], "idle"), "intent": _INTENT.get(r["intent"] or "UNKNOWN"),
            "assistant_text": r["assistant_text"], "requires_confirmation": r["requires_confirmation"],
            "transaction_preview": _preview(r["transaction_preview"]), "committed_transaction_id": r["committed_transaction_id"], "error": r["error"]}
