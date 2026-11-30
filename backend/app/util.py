from datetime import date, datetime
from zoneinfo import ZoneInfo
from .db import AuditLog

IST = ZoneInfo("Asia/Kolkata")
def today() -> date: return datetime.now(IST).date()
def normalize(name: str) -> str: return " ".join(name.casefold().split())
def audit(db, kind, tid, action, new, old=None):
    db.add(AuditLog(transaction_type=kind, transaction_id=tid, action=action, previous_values=old, updated_values=new))
