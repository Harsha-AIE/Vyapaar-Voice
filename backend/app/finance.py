"""Deterministic financial engine. Money is integer paise. The LLM never touches this.
Voided (reversed) records are kept for audit but excluded from every total and balance."""
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from . import inventory
from .db import Customer, Expense, Payment, PaymentAllocation, Sale
from .errors import FinanceError, Overpayment, StockError  # noqa: F401  (re-exported)
from .util import IST, audit as _audit_fn, normalize, today  # noqa: F401

def _pos(v: int, label: str):
    if not isinstance(v, int) or isinstance(v, bool) or v <= 0: raise FinanceError(f"{label} must be a positive integer paise amount")

def find_customers(db: Session, biz: int, name: str) -> list[Customer]:
    return list(db.scalars(select(Customer).where(Customer.business_id == biz, Customer.normalized_name == normalize(name))))

def resolve_customer(db: Session, biz: int, name: str, create: bool = True) -> Customer | None:
    found = find_customers(db, biz, name)
    if found: return found[0]
    if not create: return None
    c = Customer(business_id=biz, name=name.strip(), normalized_name=normalize(name))
    db.add(c); db.flush(); return c

def sale_paid(db: Session, sale_id: int) -> int:
    return db.scalar(select(func.coalesce(func.sum(PaymentAllocation.allocated_amount_paise), 0))
                     .join(Payment, Payment.id == PaymentAllocation.payment_id)
                     .where(PaymentAllocation.sale_id == sale_id, Payment.voided_at.is_(None)))

def outstanding(db: Session, customer_id: int) -> int:
    total = db.scalar(select(func.coalesce(func.sum(Sale.total_amount_paise), 0)).where(Sale.customer_id == customer_id, Sale.voided_at.is_(None)))
    paid = db.scalar(select(func.coalesce(func.sum(PaymentAllocation.allocated_amount_paise), 0))
                     .join(Sale, Sale.id == PaymentAllocation.sale_id).join(Payment, Payment.id == PaymentAllocation.payment_id)
                     .where(Sale.customer_id == customer_id, Sale.voided_at.is_(None), Payment.voided_at.is_(None)))
    return total - paid

_audit = _audit_fn

def record_sale(db: Session, biz: int, key: str, total: int, received: int = 0,
                customer_name: str | None = None, description: str | None = None, on: date | None = None,
                items: list[dict] | None = None) -> Sale:
    """Atomic: sale + optional payment + allocation (+ stock deduction for tracked items). Idempotent on key."""
    existing = db.scalar(select(Sale).where(Sale.business_id == biz, Sale.idempotency_key == key))
    if existing: return existing
    _pos(total, "total")
    if received < 0 or received > total: raise FinanceError("received must be between 0 and total")
    if received < total and not customer_name: raise FinanceError("credit sale needs a named customer")
    try:
        cust = resolve_customer(db, biz, customer_name) if customer_name else None
        d = on or today()
        sale = Sale(business_id=biz, customer_id=cust.id if cust else None, description=description,
                    total_amount_paise=total, transaction_date=d, idempotency_key=key)
        db.add(sale); db.flush()
        if received > 0:
            p = Payment(business_id=biz, customer_id=cust.id if cust else None, amount_paise=received, payment_date=d, idempotency_key=key + ":p")
            db.add(p); db.flush()
            db.add(PaymentAllocation(payment_id=p.id, sale_id=sale.id, allocated_amount_paise=received))
        if items: inventory.apply_sale_items(db, biz, sale.id, key, items)
        _audit(db, "sale", sale.id, "create", {"total": total, "received": received})
        db.commit(); return sale
    except Exception:
        db.rollback(); raise

def record_expense(db: Session, biz: int, key: str, amount: int, description: str | None = None,
                   category: str | None = None, on: date | None = None) -> Expense:
    existing = db.scalar(select(Expense).where(Expense.business_id == biz, Expense.idempotency_key == key))
    if existing: return existing
    _pos(amount, "amount")
    try:
        e = Expense(business_id=biz, amount_paise=amount, description=description, category=category, transaction_date=on or today(), idempotency_key=key)
        db.add(e); db.flush(); _audit(db, "expense", e.id, "create", {"amount": amount}); db.commit(); return e
    except Exception:
        db.rollback(); raise

def record_payment(db: Session, biz: int, key: str, customer_id: int, amount: int, on: date | None = None) -> Payment:
    """Allocates oldest-first against unpaid sales. Never creates a sale."""
    existing = db.scalar(select(Payment).where(Payment.business_id == biz, Payment.idempotency_key == key))
    if existing: return existing
    _pos(amount, "amount")
    owed = outstanding(db, customer_id)
    if amount > owed: raise Overpayment(owed)
    try:
        p = Payment(business_id=biz, customer_id=customer_id, amount_paise=amount, payment_date=on or today(), idempotency_key=key)
        db.add(p); db.flush()
        left = amount
        for s in db.scalars(select(Sale).where(Sale.customer_id == customer_id, Sale.voided_at.is_(None)).order_by(Sale.transaction_date, Sale.id)):
            if left == 0: break
            take = min(s.total_amount_paise - sale_paid(db, s.id), left)
            if take > 0:
                db.add(PaymentAllocation(payment_id=p.id, sale_id=s.id, allocated_amount_paise=take)); db.flush(); left -= take
        _audit(db, "payment", p.id, "create", {"amount": amount}); db.commit(); return p
    except Exception:
        db.rollback(); raise

def edit_expense(db: Session, biz: int, expense_id: int, new_amount: int) -> Expense:
    _pos(new_amount, "amount")
    e = db.get(Expense, expense_id)
    if not e or e.business_id != biz or e.voided_at: raise FinanceError("expense not found")
    old = e.amount_paise; e.amount_paise = new_amount
    inventory.sync_expense_cost(db, e.id, new_amount)
    _audit(db, "expense", e.id, "edit", {"amount": new_amount}, {"amount": old}); db.commit(); return e

def _now(): return datetime.now(timezone.utc)

def void_transaction(db: Session, biz: int, kind: str, tid: int) -> None:
    """Reversal keeps the row (audit trail) but removes it from every total and balance."""
    try:
        if kind == "expense":
            e = db.get(Expense, tid)
            if not e or e.business_id != biz or e.voided_at: raise FinanceError("expense not found")
            inventory.void_for_expense(db, tid)
            e.voided_at = _now(); _audit(db, "expense", tid, "reverse", None, {"amount": e.amount_paise})
        elif kind == "payment":
            p = db.get(Payment, tid)
            if not p or p.business_id != biz or p.voided_at: raise FinanceError("payment not found")
            if p.idempotency_key.endswith(":p"): raise FinanceError("this payment belongs to a sale; reverse the sale instead")
            p.voided_at = _now(); _audit(db, "payment", tid, "reverse", None, {"amount": p.amount_paise})
        elif kind == "sale":
            s = db.get(Sale, tid)
            if not s or s.business_id != biz or s.voided_at: raise FinanceError("sale not found")
            later = db.scalar(select(func.count()).select_from(PaymentAllocation).join(Payment, Payment.id == PaymentAllocation.payment_id)
                              .where(PaymentAllocation.sale_id == tid, Payment.voided_at.is_(None), ~Payment.idempotency_key.like("%:p")))
            if later: raise FinanceError("this sale has later customer payments; reverse those first")
            s.voided_at = _now(); inventory.void_for_sale(db, tid)
            for p in db.scalars(select(Payment).where(Payment.idempotency_key == s.idempotency_key + ":p", Payment.voided_at.is_(None))):
                p.voided_at = _now()
            _audit(db, "sale", tid, "reverse", None, {"total": s.total_amount_paise})
        else:
            raise FinanceError("unknown transaction type")
        db.commit()
    except Exception:
        db.rollback(); raise

def period(kind: str, ref: date | None = None) -> tuple[date, date]:
    ref = ref or today()
    if kind == "day": return ref, ref
    if kind == "week":
        start = ref - timedelta(days=ref.weekday()); return start, start + timedelta(days=6)
    if kind == "month":
        start = ref.replace(day=1); nxt = (start + timedelta(days=32)).replace(day=1); return start, nxt - timedelta(days=1)
    raise FinanceError("unknown period")

def repeat_customers(db: Session, biz: int, start: date, end: date) -> int:
    """Unique customers with a valid sale in [start,end] AND a valid sale on an earlier calendar day (even earlier in the period
    on a different day). Same-day multiples count once; anonymous sales are ignored."""
    base = select(Sale.customer_id, Sale.transaction_date).where(Sale.business_id == biz, Sale.customer_id.is_not(None), Sale.voided_at.is_(None))
    days: dict[int, set[date]] = {}
    for cid, d in db.execute(base.where(Sale.transaction_date <= end)):
        days.setdefault(cid, set()).add(d)
    return sum(1 for ds in days.values() if any(start <= d <= end and any(e < d for e in ds) for d in ds))

def summary(db: Session, biz: int, start: date, end: date) -> dict:
    sales = db.scalar(select(func.coalesce(func.sum(Sale.total_amount_paise), 0)).where(Sale.business_id == biz, Sale.voided_at.is_(None), Sale.transaction_date.between(start, end)))
    recv = db.scalar(select(func.coalesce(func.sum(Payment.amount_paise), 0)).where(Payment.business_id == biz, Payment.voided_at.is_(None), Payment.payment_date.between(start, end)))
    exp = db.scalar(select(func.coalesce(func.sum(Expense.amount_paise), 0)).where(Expense.business_id == biz, Expense.voided_at.is_(None), Expense.transaction_date.between(start, end)))
    owed = sum(outstanding(db, c) for c in db.scalars(select(Customer.id).where(Customer.business_id == biz)))
    return {"sales_paise": sales, "received_paise": recv, "expenses_paise": exp, "recorded_cash_surplus_paise": recv - exp,
            "outstanding_paise": owed, "repeat_customers": repeat_customers(db, biz, start, end)}
