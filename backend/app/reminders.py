"""Payment reminders: prepared text only. Statuses are 'prepared' and 'share_initiated'; 'sent'/'delivered' do not exist because
delivery cannot be observed without a messaging API."""
from datetime import datetime, timezone
from sqlalchemy import select
from sqlalchemy.orm import Session
from . import finance as F
from .config import LANGS
from .db import Business, Customer, PaymentReminder
from .errors import FinanceError
from .services.localization import money, msg

def prepare(db: Session, biz: int, customer_id: int, lang: str | None = None) -> PaymentReminder:
    c = db.get(Customer, customer_id)
    if not c or c.business_id != biz: raise FinanceError("customer not found")
    owed = F.outstanding(db, c.id)
    if owed <= 0: raise FinanceError("customer has nothing outstanding")
    b = db.get(Business, biz); L = lang if lang in LANGS else (b.preferred_language if b and b.preferred_language in LANGS else "en")
    text = msg("reminder_text", L, who=c.name, biz=b.name if b else "", amount=money(owed, L))
    r = PaymentReminder(business_id=biz, customer_id=c.id, amount_due_paise=owed, language=L, text=text)
    db.add(r); db.commit(); return r

def mark_share_initiated(db: Session, biz: int, rid: int, channel: str) -> PaymentReminder:
    r = db.get(PaymentReminder, rid)
    if not r or r.business_id != biz: raise FinanceError("reminder not found")
    if channel not in ("whatsapp", "sms", "copy"): raise FinanceError("unknown channel")
    r.status, r.channel, r.share_initiated_at = "share_initiated", channel, datetime.now(timezone.utc); db.commit(); return r

def view(r: PaymentReminder) -> dict:
    return {"id": r.id, "customerId": str(r.customer_id), "amountDue": r.amount_due_paise / 100, "language": r.language, "text": r.text,
            "status": r.status, "channel": r.channel, "createdAt": r.created_at.isoformat(),
            "statusNote": "Prepared only. Share started means the share sheet was opened; sending and delivery are not confirmed." }
