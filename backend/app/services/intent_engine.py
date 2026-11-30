"""Turns a transcript into a validated Parsed intent. Groq understands; Python validates; rules are an explicit fallback."""
import re
import logging
logger = logging.getLogger(__name__)
from dataclasses import dataclass
from pydantic import ValidationError
from app import parser as P
from app.parser import Parsed
from app.prompts.intent_extraction import build
from app.schemas.intent import IntentResult, to_paise
from app.units import to_milli, base_of
from . import groq_client
from .errors import ProviderError

MAX_ATTEMPTS = 2  # one retry on malformed/invalid model output

@dataclass
class Understood:
    parsed: Parsed
    source: str            # "groq" | "rules"
    note: str | None = None  # why the fallback was used (provider error kind), if it was

_UNSUPPORTED = {"UPDATE_PRODUCT"}  # product edits are UI/REST only

def _qty(r: IntentResult):
    return to_milli(r.quantity, r.unit) if r.quantity is not None and r.unit else None

def _items(r: IntentResult) -> list[dict]:
    out = []
    if len(r.items) > 30: raise ValueError("too many items")
    for it in r.items:
        q = to_milli(it.quantity, it.unit)
        if not q: raise ValueError("invalid item quantity/unit")
        out.append({"name": it.name, "qty_milli": q[0], "unit": q[1], "unit_price_paise": to_paise(it.unit_price), "line_paise": to_paise(it.line_total)})
    return out

def _amount_in_transcript(paise: int | None, transcript: str) -> bool:
    """Reject model amounts that contradict digits the speaker actually said (spoken-word numbers can't be checked)."""
    if paise is None: return True
    digits = P.numbers(transcript)
    return not digits or paise in digits or paise in {a + b for a in digits for b in digits}

def to_parsed(r: IntentResult, transcript: str) -> Parsed:
    i = r.intent
    total, recv, amt, old = to_paise(r.total_amount), to_paise(r.received_amount), to_paise(r.amount), to_paise(r.old_amount)
    flags = []
    for name, v in (("total", total), ("received", recv), ("amount", amt)):
        if v is not None and not (name == "received" and v == 0 and (r.credit or i == "RECORD_CREDIT_SALE")) and not _amount_in_transcript(v, transcript):
            flags.append(f"{name}_mismatch")
            if name == "total": total = None
            elif name == "received": recv = None
            else: amt = None
    if amt is not None and amt <= 0: amt = None
    if total is not None and total <= 0: total = None
    base = dict(customer=r.customer_name, description=r.description, flags=flags + list(r.ambiguities))
    if i in ("RECORD_SALE", "RECORD_CREDIT_SALE"):
        if len(list(P._QTY.finditer(transcript))) > len(r.items): raise ValueError("omitted sale lines")
        if rule_flags := P.parse(transcript).flags:
            base["flags"].extend(rule_flags)
        if recv is None and re.search(r"\b(?:paid|payment|credit|balance|remaining)\b",transcript.casefold()): base["flags"].append("payment_unclear")
        if (i == "RECORD_CREDIT_SALE" or r.credit) and recv is None: recv = 0
        if r.payment_unclear and recv is None: base["flags"].append("payment_unclear")
        return Parsed("RECORD_SALE", amount_paise=total if total is not None else amt, received_paise=recv, items=_items(r) or None, **base)
    if i == "RECORD_EXPENSE": return Parsed("RECORD_EXPENSE", amount_paise=amt, **base)
    if i == "RECORD_PAYMENT": return Parsed("RECORD_PAYMENT", amount_paise=amt, **base)
    if i == "GET_CUSTOMER_BALANCE": return Parsed("GET_CUSTOMER_BALANCE", **base)
    if i in ("GET_DAILY_SUMMARY", "GET_WEEKLY_SUMMARY", "GET_MONTHLY_SUMMARY"):
        return Parsed("GET_SUMMARY", period={"GET_DAILY_SUMMARY": "day", "GET_WEEKLY_SUMMARY": "week", "GET_MONTHLY_SUMMARY": "month"}[i])
    if i == "GET_REPEAT_CUSTOMERS": return Parsed("GET_REPEAT_CUSTOMERS", period=r.period or "week")
    if i == "CORRECT_PENDING_TRANSACTION":
        return Parsed("CORRECT_PENDING", amount_paise=amt if amt is not None else total, received_paise=recv, field=r.amount_field, **base)
    if i == "EDIT_TRANSACTION": return Parsed("EDIT_TRANSACTION", amount_paise=amt, old_paise=old, target_type=r.target_type or "expense", date_hint=r.date_hint, **base)
    if i == "REVERSE_TRANSACTION": return Parsed("REVERSE_TRANSACTION", amount_paise=amt if amt is not None else old, target_type=r.target_type, date_hint=r.date_hint, **base)
    if i == "CHANGE_LANGUAGE": return Parsed("CHANGE_LANGUAGE", lang=r.target_language)
    if i == "VOICE_NAVIGATION": return Parsed("NAVIGATE", target=r.target_screen)
    if i == "RECORD_STOCK_PURCHASE":
        if len(list(P._QTY.finditer(transcript))) > max(1, len(r.items)): raise ValueError("omitted stock lines")
        if r.items: return Parsed("STOCK_BATCH", items=_items(r), amount_paise=amt, flags=flags + list(r.ambiguities))
        q = _qty(r); return Parsed("STOCK_PURCHASE", product=r.product_name, qty_milli=q[0] if q else None, unit=q[1] if q else None, amount_paise=amt if amt is not None else total, flags=flags)
    if i == "ADD_PRODUCT":
        q = _qty(r)
        return Parsed("ADD_PRODUCT", product=r.product_name, qty_milli=q[0] if q else None, unit=q[1] if q else base_of(r.unit), unit_price_paise=to_paise(r.unit_price))
    if i in ("GET_PRICE", "SET_PRICE"):
        if i == "SET_PRICE" and r.unit and r.unit not in ("kg", "l", "piece", "packet"): raise ValueError("price must be per base unit")
        q = _qty(r)
        if r.quantity is not None and not q: raise ValueError("invalid query quantity")
        return Parsed(i, product=r.product_name, qty_milli=q[0] if q else None, unit=q[1] if q else base_of(r.unit), unit_price_paise=to_paise(r.unit_price), items=_items(r) or None)
    if i in ("BUSINESS_QUERY", "GET_CUSTOMER_HISTORY"):
        return Parsed("BUSINESS_QUERY", query_kind=r.query_kind or ("customer_history" if i == "GET_CUSTOMER_HISTORY" else "summary"), customer=r.customer_name, period=r.period or "month")
    if i == "GET_INVENTORY": return Parsed("GET_INVENTORY", product=r.product_name)
    if i == "GET_LOW_STOCK": return Parsed("GET_LOW_STOCK")
    if i == "PREPARE_PAYMENT_REMINDER": return Parsed("PREPARE_REMINDER", customer=r.customer_name)
    if i == "VOICE_ONBOARDING": return Parsed("ONBOARDING", business=r.business_name)
    if i == "HELP": return Parsed("HELP")
    if i in _UNSUPPORTED: return Parsed("UNSUPPORTED")
    return Parsed("UNKNOWN", flags=flags)

async def understand(transcript: str, language: str, pending: dict | None, awaiting_slot: bool = False) -> Understood:
    rule = P.parse(transcript)
    # Explicit bill/sell syntax is deterministic and needs no external service.
    if re.match(r"^(bill|sell)\s*:", transcript.strip(), re.I): return Understood(rule, "rules")
    # Safety gate: yes/no never depends on the model.
    if rule.intent in ("CONFIRM", "CANCEL"):
        return Understood(rule, "rules")
    # Short slot answers ("500", "Ramesh") while we are waiting for one don't need an LLM round trip.
    if awaiting_slot and rule.intent == "UNKNOWN" and (P.numbers(transcript) or len(P.tokens(transcript)) <= 3):
        return Understood(rule, "rules")
    note = None
    try:
        last = None
        for _ in range(MAX_ATTEMPTS):
            try:
                raw = await groq_client.chat_json(build(transcript, language, pending))
                res = IntentResult.model_validate(raw)
                if res.intent in ("CONFIRM", "CANCEL"):  # model said yes/no but the rule gate did not agree -> treat as unclear
                    return Understood(Parsed("UNKNOWN"), "groq")
                parsed = to_parsed(res, transcript)
                if parsed.intent == "UNKNOWN" and rule.intent not in ("UNKNOWN", "CONFIRM", "CANCEL"):
                    return Understood(rule, "rules", "llm_unknown")   # model unsure, deterministic parser is not
                return Understood(parsed, "groq")
            except ValidationError as exc:
                logger.warning("Groq schema errors: %s", [(e["loc"], e["type"]) for e in exc.errors()])
                last = "invalid_output"
            except ValueError:
                last = "invalid_output"
            except ProviderError as e:
                if e.kind != "invalid_output": raise
                last = "invalid_output"
        note = last
    except ProviderError as e:
        logger.error(
            "Groq failed | kind=%s | status=%s | message=%s",
            e.kind,
            e.status,
            e.message
        )
        note = e.kind
    return Understood(rule, "rules", note)
