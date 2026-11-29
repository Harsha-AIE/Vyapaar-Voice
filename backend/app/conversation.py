"""Persistent multi-turn state machine. Money only moves through finance.py after explicit CONFIRM."""
import uuid
from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session
from . import finance as F
from .db import Customer, VoiceSession
from .parser import Parsed, numbers, parse

TTL = timedelta(minutes=10)
def rs(p: int) -> str: return f"{p // 100}" if p % 100 == 0 else f"{p / 100:.2f}"

def new_session(db: Session, biz: int, lang: str) -> VoiceSession:
    s = VoiceSession(id=uuid.uuid4().hex, business_id=biz, language=lang, current_state="IDLE",
                     expires_at=datetime.now(timezone.utc) + TTL)
    db.add(s); db.commit(); return s

def _reply(s, text, state, **kw):
    return {"session_id": s.id, "state": state, "assistant_text": text, "requires_confirmation": state == "AWAITING_CONFIRMATION",
            "transaction_preview": kw.get("preview"), "committed_transaction_id": kw.get("committed"),
            "intent": kw.get("intent"), "error": kw.get("error")}

def _preview_text(p: dict) -> str:
    if p["kind"] == "sale":
        left = p["total"] - p["received"]
        who = p.get("customer") or "the customer"
        return (f"{who} purchased {p.get('description') or 'items'} worth {rs(p['total'])} rupees, paid {rs(p['received'])} rupees, "
                f"and has {rs(left)} rupees remaining. Shall I save this?")
    if p["kind"] == "expense":
        return f"You spent {rs(p['amount'])} rupees on {p.get('description') or 'expenses'} today. Shall I save it?"
    return f"{p['customer']} currently owes {rs(p['owed'])} rupees. Shall I record the payment of {rs(p['amount'])} rupees?"

def _next(s: VoiceSession, p: dict, db: Session):
    """Ask for exactly one missing item, else request confirmation."""
    if p["kind"] == "sale":
        if p.get("total") is None: return "How much were the items?", "CLARIFICATION_REQUIRED"
        if p.get("received") is None: return f"How much did {p.get('customer') or 'the customer'} pay?", "CLARIFICATION_REQUIRED"
        if p["received"] > p["total"]: return "That is more than the sale amount. How much was actually paid?", "CLARIFICATION_REQUIRED"
        if p["received"] < p["total"] and not p.get("customer"): return "Who is the customer? Credit needs a name.", "CLARIFICATION_REQUIRED"
    if p["kind"] == "expense" and p.get("amount") is None: return "How much did you spend?", "CLARIFICATION_REQUIRED"
    if p["kind"] == "payment":
        if not p.get("customer"): return "Which customer paid?", "CLARIFICATION_REQUIRED"
        if p.get("amount") is None: return "How much did they pay?", "CLARIFICATION_REQUIRED"
    return _preview_text(p), "AWAITING_CONFIRMATION"

def _fill(s: VoiceSession, p: dict, text: str):
    nums = numbers(text)
    if not nums: return
    if p["kind"] == "sale":
        if p.get("total") is None: p["total"] = nums[0]
        elif p.get("received") is None: p["received"] = nums[0]
    elif p.get("amount") is None: p["amount"] = nums[0]

def handle_text(db: Session, session_id: str, text: str, request_id: str, control: str | None = None) -> dict:
    s = db.get(VoiceSession, session_id)
    if s is None: raise KeyError("session")
    if s.expires_at.replace(tzinfo=timezone.utc) < datetime.now(timezone.utc):
        s.pending_transaction = None; s.current_state = "IDLE"
        db.commit(); return _reply(s, "This conversation expired. Please start again.", "IDLE", error="session_expired")
    s.expires_at = datetime.now(timezone.utc) + TTL
    biz = s.business_id; pend = dict(s.pending_transaction) if s.pending_transaction else None
    P: Parsed = Parsed({"confirm": "CONFIRM", "cancel": "CANCEL"}[control]) if control in ("confirm", "cancel") else parse(text)

    if P.intent == "CANCEL":
        s.pending_transaction = None; s.current_state = "CANCELLED"; db.commit()
        return _reply(s, "Cancelled. Nothing was saved.", "CANCELLED", intent="CANCEL")

    if P.intent == "CONFIRM":
        if not pend or s.current_state != "AWAITING_CONFIRMATION":
            return _reply(s, "There is nothing waiting for confirmation.", s.current_state, intent="CONFIRM")
        key = f"{s.id}:{pend['nonce']}"   # same pending txn => same key => idempotent retry
        try:
            if pend["kind"] == "sale":
                sale = F.record_sale(db, biz, key, pend["total"], pend["received"], pend.get("customer"), pend.get("description"))
                msg, tid = "Sale saved successfully.", f"sale:{sale.id}"
                if sale.customer_id: msg += f" {pend['customer']} has {rs(F.outstanding(db, sale.customer_id))} rupees remaining."
            elif pend["kind"] == "expense":
                e = F.record_expense(db, biz, key, pend["amount"], pend.get("description")); msg, tid = "Expense saved.", f"expense:{e.id}"
            else:
                pay = F.record_payment(db, biz, key, pend["customer_id"], pend["amount"])
                msg = f"Payment saved. {pend['customer']} has {rs(F.outstanding(db, pend['customer_id']))} rupees remaining."; tid = f"payment:{pay.id}"
        except F.FinanceError as exc:
            db.rollback(); s.current_state = "ERROR"; db.commit()
            return _reply(s, "I could not save that: " + str(exc), "ERROR", error=str(exc))
        s.pending_transaction = None; s.current_state = "COMPLETED"; db.commit()
        return _reply(s, msg, "COMPLETED", committed=tid, intent="CONFIRM")

    # slot-filling answer to a clarification
    if pend and s.current_state == "CLARIFICATION_REQUIRED" and P.intent == "UNKNOWN":
        _fill(s, pend, text)
        text_out, state = _next(s, pend, db)
        s.pending_transaction = pend; s.current_state = state; db.commit()
        return _reply(s, text_out, state, preview=pend)
    if pend and s.current_state == "AWAITING_CONFIRMATION" and P.intent == "UNKNOWN" and numbers(text):
        _fill(s, {**pend, "total": None} if False else pend, text)  # corrections need explicit field; ask instead
        return _reply(s, "Please say which amount to change, or say yes or no.", "AWAITING_CONFIRMATION", preview=pend)

    if P.intent in ("GET_DAILY_SUMMARY", "GET_REPEAT_CUSTOMERS"):
        start, end = F.period(P.period)
        d = F.summary(db, biz, start, end)
        if P.intent == "GET_REPEAT_CUSTOMERS":
            msg = f"{d['repeat_customers']} returning customers this {P.period}."
        else:
            msg = (f"Your total sales are {rs(d['sales_paise'])} rupees. You received {rs(d['received_paise'])} rupees and spent "
                   f"{rs(d['expenses_paise'])} rupees. Your recorded cash surplus is {rs(d['recorded_cash_surplus_paise'])} rupees.")
        s.current_state = "COMPLETED"; db.commit(); return _reply(s, msg, "COMPLETED", intent=P.intent)

    nonce = uuid.uuid4().hex[:8]
    if P.intent == "RECORD_SALE":
        pend = {"kind": "sale", "nonce": nonce, "customer": P.customer, "description": P.description, "total": P.amount_paise, "received": P.received_paise}
    elif P.intent == "RECORD_EXPENSE":
        pend = {"kind": "expense", "nonce": nonce, "amount": P.amount_paise, "description": P.description}
    elif P.intent == "RECORD_PAYMENT":
        cust = F.find_customers(db, biz, P.customer)[0] if P.customer and F.find_customers(db, biz, P.customer) else None
        if not cust: return _reply(s, "I could not find that customer. Who paid?", "CLARIFICATION_REQUIRED", intent=P.intent)
        owed = F.outstanding(db, cust.id)
        amt = P.amount_paise if P.amount_paise is not None else owed
        if owed == 0: return _reply(s, f"{cust.name} has nothing outstanding.", "COMPLETED", intent=P.intent)
        if amt > owed: return _reply(s, f"{cust.name} owes only {rs(owed)} rupees. How much did they pay?", "CLARIFICATION_REQUIRED", intent=P.intent)
        pend = {"kind": "payment", "nonce": nonce, "customer": cust.name, "customer_id": cust.id, "amount": amt, "owed": owed}
    else:
        s.current_state = "IDLE"; db.commit()
        return _reply(s, "Sorry, I did not understand. Try: 'Ramesh bought groceries worth 800 and paid 500'.", "IDLE", intent="UNKNOWN")
    out, state = _next(s, pend, db)
    s.pending_transaction = pend; s.current_state = state; db.commit()
    return _reply(s, out, state, preview=pend, intent=P.intent)
