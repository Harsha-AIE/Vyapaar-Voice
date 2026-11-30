from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session
from app import reminders as REM
from app.db import PaymentReminder, User
from app.deps import current_user, get_db
from app.errors import FinanceError

router = APIRouter()

class ReminderIn(BaseModel):
    customer_id: int
    language: str | None = None

class ShareIn(BaseModel):
    channel: str   # whatsapp | sms | copy

@router.get("/reminders")
def list_reminders(customer_id: int | None = None, u: User = Depends(current_user), db: Session = Depends(get_db)):
    q = select(PaymentReminder).where(PaymentReminder.business_id == u.business_id).order_by(PaymentReminder.id.desc()).limit(50)
    if customer_id is not None: q = q.where(PaymentReminder.customer_id == customer_id)
    return [REM.view(r) for r in db.scalars(q)]

@router.post("/reminders", status_code=201)
def prepare(body: ReminderIn, u: User = Depends(current_user), db: Session = Depends(get_db)):
    """Prepares reminder text from the live outstanding balance. Nothing is sent."""
    try: return REM.view(REM.prepare(db, u.business_id, body.customer_id, body.language))
    except FinanceError as e: raise HTTPException(404 if "not found" in str(e) else 409, str(e))

@router.post("/reminders/{rid}/share-initiated")
def share_initiated(rid: int, body: ShareIn, u: User = Depends(current_user), db: Session = Depends(get_db)):
    """Records that the owner opened a share sheet/link. This is NOT sent/delivered: that cannot be observed."""
    try: return REM.view(REM.mark_share_initiated(db, u.business_id, rid, body.channel))
    except FinanceError as e: raise HTTPException(404 if "not found" in str(e) else 400, str(e))
