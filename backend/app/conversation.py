"""Persistent multi-turn state machine. Money only moves through finance.py after an explicit CONFIRM bound to the
current pending revision (nonce). Every correction creates a new nonce, so earlier confirmations can never apply."""
import uuid
from datetime import datetime, timedelta, timezone
from sqlalchemy import select
from sqlalchemy.orm import Session
from . import finance as F
from .config import LANGS
from .db import Customer, Expense, Payment, Sale, VoiceSession
from .parser import Parsed, customer_token, numbers, parse
from .services.localization import ITEMS, PERIOD, THE_CUSTOMER, money, msg

TTL = timedelta(minutes=10)
MAX_PAISE = 10_000_000 * 100
SCREENS = {"dashboard": "/", "transactions": "/transactions", "customers": "/customers", "reports": "/reports", "settings": "/settings"}

def new_session(db: Session, biz: int, lang: str) -> VoiceSession:
    s = VoiceSession(id=uuid.uuid4().hex, business_id=biz, language=lang if lang in LANGS else "en", current_state="IDLE",
                     expires_at=datetime.now(timezone.utc) + TTL)
    db.add(s); db.commit(); return s

def _reply(s, text, state=None, **kw):
    return {"session_id": s.id, "state": state or s.current_state, "assistant_text": text,
            "requires_confirmation": (state or s.current_state) == "AWAITING_CONFIRMATION",
            "transaction_preview": kw.get("preview"), "committed_transaction_id": kw.get("committed"),
            "intent": kw.get("intent"), "error": kw.get("error"), "ui_action": kw.get("ui"), "language": s.language}

def _who(p, L): return p.get("customer") or THE_CUSTOMER[L]

def _preview_text(p: dict, L: str) -> str:
    k = p["kind"]
    if k == "sale":
        return msg("sale_preview", L, who=_who(p, L), desc=p.get("description") or ITEMS[L], total=money(p["total"], L),
                   paid=money(p["received"], L), left=money(p["total"] - p["received"], L))
    if k == "expense":
        return msg("expense_preview", L, amount=money(p["amount"], L), desc=p.get("description") or "—")
    if k == "payment":
        return msg("payment_preview", L, who=p["customer"], owed=money(p["owed"], L), amount=money(p["amount"], L))
    if k == "edit_expense":
        return msg("edit_preview", L, desc=p["label"], old=money(p["old"], L), new=money(p["new"], L))
    return msg("reverse_preview", L, kind=msg("kind_" + p["txn_type"], L), label=p["label"], amount=money(p["amount"], L))

def _next(p: dict, L: str) -> tuple[str, str]:
    """Ask for exactly one missing item, otherwise request confirmation."""
    k = p["kind"]; p["asking"] = None
    def ask(slot, text): p["asking"] = slot; return text, "CLARIFICATION_REQUIRED"
    if k == "sale":
        if p.get("total") is None: return ask("total", msg("ask_total", L))
        if p.get("received") is None: return ask("received", msg("ask_received", L, who=_who(p, L)))
        if p["received"] < p["total"] and not p.get("customer"): return ask("customer", msg("ask_customer", L))
    elif k == "expense":
        if p.get("amount") is None: return ask("amount", msg("ask_expense_amount", L))
    elif k == "payment":
        if not p.get("customer"): return ask("customer", msg("ask_customer", L))
        if p.get("amount") is None: return ask("amount", msg("ask_pay_amount", L, who=p["customer"], owed=money(p["owed"], L)))
    elif k == "edit_expense":
        if p.get("new") is None: return ask("amount", msg("need_new_amount", L))
    return _preview_text(p, L), "AWAITING_CONFIRMATION"

def _set(s, p, text, state):
    s.pending_transaction = p; s.current_state = state
    return state

def _clean_name(text: str) -> str | None:
    w = [x.strip(".,!?;:।") for x in text.split()]
    w = [x for x in w if x]
    if not w or len(w) > 3 or any(c.isdigit() for x in w for c in x) or not any(c.isalpha() for x in w for c in x): return None
    return " ".join(w)[:60]

def _resolve_payer(db, biz, p, name, L):
    """Returns an error message, or None after filling customer/owed on the pending payment."""
    found = F.find_customers(db, biz, name)
    if not found: return msg("customer_not_found", L)
    c = found[0]; owed = F.outstanding(db, c.id)
    if owed == 0: return msg("nothing_owed", L, who=c.name)
    p.update(customer=c.name, customer_id=c.id, owed=owed)
    return None

def _fill(db, biz, p, P: Parsed, text, L) -> str | None:
    asking = p.get("asking")
    if asking in ("total", "received", "amount"):
        nums = numbers(text)
        v = nums[0] if nums else P.amount_paise
        if v is None or v <= 0: return msg("didnt_catch_amount", L)
        if v > MAX_PAISE: return msg("amount_too_high", L, max=money(MAX_PAISE, L))
        if p["kind"] == "sale":
            if asking == "received" and v > p["total"]: return msg("amount_too_high", L, max=money(p["total"], L))
            p["total" if asking == "total" else "received"] = v
        elif p["kind"] == "payment":
            if v > p["owed"]: return msg("amount_too_high", L, max=money(p["owed"], L))
            p["amount"] = v
        elif p["kind"] == "edit_expense": p["new"] = v
        else: p["amount"] = v
    elif asking == "customer":
        name = _clean_name(text)
        if not name: return msg("didnt_catch_name", L)
        if p["kind"] == "payment":
            err = _resolve_payer(db, biz, p, name, L)
            if err: return err
        else: p["customer"] = name
    return None

def _find_txns(db, biz, P: Parsed, amount: int | None) -> list[dict]:
    kinds = [P.target_type] if P.target_type else ["sale", "expense", "payment"]
    today = F.today(); want = {"today": today, "yesterday": today - timedelta(days=1)}.get(P.date_hint or "")
    kw = (P.description or "").casefold(); cust = (P.customer or "").casefold()
    names = {c.id: c.name for c in db.scalars(select(Customer).where(Customer.business_id == biz))}
    out = []
    if "expense" in kinds:
        for e in db.scalars(select(Expense).where(Expense.business_id == biz, Expense.voided_at.is_(None))):
            lab = e.description or e.category or "expense"
            out.append(dict(type="expense", id=e.id, label=lab, amount=e.amount_paise, date=e.transaction_date, hay=lab.casefold(), cust=""))
    if "sale" in kinds:
        for x in db.scalars(select(Sale).where(Sale.business_id == biz, Sale.voided_at.is_(None))):
            lab = x.description or names.get(x.customer_id) or "sale"
            out.append(dict(type="sale", id=x.id, label=lab, amount=x.total_amount_paise, date=x.transaction_date, hay=(x.description or "").casefold(), cust=names.get(x.customer_id, "").casefold()))
    if "payment" in kinds:
        for x in db.scalars(select(Payment).where(Payment.business_id == biz, Payment.voided_at.is_(None))):
            if x.idempotency_key.endswith(":p"): continue
            out.append(dict(type="payment", id=x.id, label=names.get(x.customer_id, "payment"), amount=x.amount_paise, date=x.payment_date, hay="", cust=names.get(x.customer_id, "").casefold()))
    return [t for t in out if (not kw or kw in t["hay"] or kw in t["label"].casefold()) and (not cust or cust in t["cust"])
            and (amount is None or t["amount"] == amount) and (want is None or t["date"] == want)]

def _commit(db, s, p, L):
    biz, key = s.business_id, f"{s.id}:{p['nonce']}"
    k = p["kind"]
    if k == "sale":
        sale = F.record_sale(db, biz, key, p["total"], p["received"], p.get("customer"), p.get("description"))
        text = msg("sale_saved", L)
        if sale.customer_id: text += " " + msg("remaining", L, who=p["customer"], left=money(F.outstanding(db, sale.customer_id), L))
        return text, f"sale:{sale.id}"
    if k == "expense":
        e = F.record_expense(db, biz, key, p["amount"], p.get("description")); return msg("expense_saved", L), f"expense:{e.id}"
    if k == "payment":
        pay = F.record_payment(db, biz, key, p["customer_id"], p["amount"])
        return msg("payment_saved", L) + " " + msg("remaining", L, who=p["customer"], left=money(F.outstanding(db, p["customer_id"]), L)), f"payment:{pay.id}"
    if k == "edit_expense":
        F.edit_expense(db, biz, p["id"], p["new"]); return msg("edit_saved", L, new=money(p["new"], L)), f"expense:{p['id']}"
    F.void_transaction(db, biz, p["txn_type"], p["id"]); return msg("reverse_done", L), f"{p['txn_type']}:{p['id']}"

def handle(db: Session, session_id: str, text: str, parsed: Parsed | None = None, control: str | None = None, lang: str | None = None) -> dict:
    s = db.get(VoiceSession, session_id)
    if s is None: raise KeyError("session")
    if lang in LANGS: s.language = lang
    L, biz = s.language, s.business_id
    if s.expires_at.replace(tzinfo=timezone.utc) < datetime.now(timezone.utc):
        s.pending_transaction = None; s.current_state = "IDLE"; db.commit()
        return _reply(s, msg("expired", L), "IDLE", error="session_expired")
    s.expires_at = datetime.now(timezone.utc) + TTL
    pend = dict(s.pending_transaction) if s.pending_transaction else None
    P = {"confirm": Parsed("CONFIRM"), "cancel": Parsed("CANCEL")}.get(control or "") or parsed or parse(text)
    if control == "correct":
        return _reply(s, msg("need_new_amount", L) if pend else msg("nothing_to_change", L), preview=pend)
    state = s.current_state

    def done(text_out, st, **kw):
        s.current_state = st; db.commit(); return _reply(s, text_out, st, **kw)
    def keep(text_out, **kw):  # answer without disturbing a pending transaction
        db.commit(); return _reply(s, text_out, preview=pend, **kw)

    if P.intent == "CANCEL":
        s.pending_transaction = None; return done(msg("cancelled", L), "CANCELLED", intent="CANCEL")

    if P.intent == "CONFIRM":
        if not pend or state != "AWAITING_CONFIRMATION": return keep(msg("nothing_pending", L), intent="CONFIRM")
        try:
            out, tid = _commit(db, s, pend, L)
        except F.FinanceError as exc:
            db.rollback(); s.pending_transaction = None
            return done(msg("save_failed", L, why=str(exc)), "ERROR", error=str(exc))
        s.pending_transaction = None
        return done(out, "COMPLETED", committed=tid, intent="CONFIRM")

    # ---- read-only / UI intents: never disturb the pending transaction
    if P.intent in ("GET_SUMMARY", "GET_DAILY_SUMMARY"):
        d = F.summary(db, biz, *F.period(P.period))
        return keep(msg("summary", L, period=PERIOD[P.period][L], sales=money(d["sales_paise"], L), recv=money(d["received_paise"], L),
                        spent=money(d["expenses_paise"], L), surplus=money(d["recorded_cash_surplus_paise"], L)), intent=P.intent)
    if P.intent == "GET_REPEAT_CUSTOMERS":
        n = F.repeat_customers(db, biz, *F.period(P.period))
        return keep(msg("repeat", L, n=n, period=PERIOD[P.period][L]), intent=P.intent)
    if P.intent == "GET_CUSTOMER_BALANCE":
        if not P.customer: return keep(msg("didnt_catch_name", L), intent=P.intent)
        f = F.find_customers(db, biz, P.customer)
        if not f: return keep(msg("customer_unknown", L), intent=P.intent)
        return keep(msg("balance", L, who=f[0].name, owed=money(F.outstanding(db, f[0].id), L)), intent=P.intent)
    if P.intent == "HELP": return keep(msg("help", L), intent="HELP")
    if P.intent == "UNSUPPORTED": return keep(msg("unsupported", L), intent="UNSUPPORTED")
    if P.intent == "NAVIGATE" and P.target in SCREENS:
        return keep(msg("navigating", L), intent="NAVIGATE", ui={"type": "navigate", "to": SCREENS[P.target]})
    if P.intent == "CHANGE_LANGUAGE" and P.lang in LANGS:
        s.language = P.lang
        return keep(msg("lang_changed", P.lang), intent="CHANGE_LANGUAGE", ui={"type": "language", "code": P.lang})

    # ---- correcting the pending transaction (invalidates any earlier confirmation)
    if P.intent == "CORRECT_PENDING":
        if not pend or state not in ("AWAITING_CONFIRMATION", "CLARIFICATION_REQUIRED"):
            return keep(msg("nothing_to_change", L), intent=P.intent)
        k, amt = pend["kind"], P.amount_paise
        if P.customer and k == "sale": pend["customer"] = P.customer
        if amt is not None:
            if amt <= 0 or amt > MAX_PAISE: return keep(msg("amount_too_high", L, max=money(MAX_PAISE, L)), intent=P.intent)
            if k == "sale":
                fld = P.field
                if fld is None and P.received_paise is not None: pend["received"] = P.received_paise; fld = "both"
                if fld is None:
                    if pend.get("total") is not None and pend.get("received") is not None: return keep(msg("which_amount", L), intent=P.intent)
                    fld = "received" if pend.get("total") is not None else "total"
                if fld in ("total", "both"): pend["total"] = amt
                elif fld == "received": pend["received"] = amt
                if pend.get("total") is not None and pend.get("received") is not None and pend["received"] > pend["total"]:
                    return keep(msg("amount_too_high", L, max=money(pend["total"], L)), intent=P.intent)
            elif k == "payment":
                if amt > pend["owed"]: return keep(msg("amount_too_high", L, max=money(pend["owed"], L)), intent=P.intent)
                pend["amount"] = amt
            elif k == "edit_expense": pend["new"] = amt
            elif k == "expense": pend["amount"] = amt
            else: return keep(msg("nothing_to_change", L), intent=P.intent)
        pend["nonce"] = uuid.uuid4().hex[:8]
        out, st = _next(pend, L); s.pending_transaction = pend
        return done(out, st, preview=pend, intent=P.intent)

    # ---- answering a clarification question
    if P.intent == "UNKNOWN" and pend:
        if state == "CLARIFICATION_REQUIRED":
            err = _fill(db, biz, pend, P, text, L)
            if err: return keep(err)
            if pend["kind"] == "payment" and pend.get("amount") is not None and pend["amount"] > pend["owed"]: pend["amount"] = None
            pend["nonce"] = uuid.uuid4().hex[:8]
            out, st = _next(pend, L); s.pending_transaction = pend
            return done(out, st, preview=pend)
        return keep(msg("please_confirm", L))

    # ---- new transactions
    nonce = uuid.uuid4().hex[:8]
    if P.intent == "RECORD_SALE":
        new = {"kind": "sale", "nonce": nonce, "customer": P.customer, "description": P.description, "total": P.amount_paise, "received": P.received_paise}
        if new["total"] is not None and new["received"] is not None and new["received"] > new["total"]: new["received"] = None
    elif P.intent == "RECORD_EXPENSE":
        new = {"kind": "expense", "nonce": nonce, "amount": P.amount_paise, "description": P.description}
    elif P.intent == "RECORD_PAYMENT":
        new = {"kind": "payment", "nonce": nonce, "customer": None, "customer_id": None, "owed": 0, "amount": P.amount_paise}
        if P.customer:
            err = _resolve_payer(db, biz, new, P.customer, L)
            if err:
                new["customer"] = None; s.pending_transaction = new; new["asking"] = "customer"
                return done(err, "CLARIFICATION_REQUIRED", intent=P.intent)
            if new["amount"] is not None and new["amount"] > new["owed"]:
                new["amount"] = None
                s.pending_transaction = new; new["asking"] = "amount"
                return done(msg("amount_too_high", L, max=money(new["owed"], L)), "CLARIFICATION_REQUIRED", preview=new, intent=P.intent)
    elif P.intent in ("EDIT_TRANSACTION", "REVERSE_TRANSACTION"):
        editing = P.intent == "EDIT_TRANSACTION"
        if editing and P.target_type not in (None, "expense"): return keep(msg("only_expense_edit", L), intent=P.intent)
        if editing: P.target_type = "expense"
        found = _find_txns(db, biz, P, P.old_paise if editing else P.amount_paise)
        if not found: return keep(msg("txn_not_found", L), intent=P.intent)
        if len(found) > 1: return keep(msg("txn_multiple", L, n=len(found)), intent=P.intent)
        t = found[0]
        new = ({"kind": "edit_expense", "nonce": nonce, "id": t["id"], "label": t["label"], "old": t["amount"], "new": P.amount_paise}
               if editing else {"kind": "reverse", "nonce": nonce, "txn_type": t["type"], "id": t["id"], "label": t["label"], "amount": t["amount"]})
    else:
        return keep(msg("unknown", L), intent="UNKNOWN") if pend else done(msg("unknown", L), "IDLE", intent="UNKNOWN")
    out, st = _next(new, L); s.pending_transaction = new
    return done(out, st, preview=new, intent=P.intent)
