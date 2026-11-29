"""Deterministic financial engine. Money is integer paise. The LLM never touches this."""
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from .db import AuditLog, Customer, Expense, Payment, PaymentAllocation, Sale

IST = ZoneInfo("Asia/Kolkata")

class FinanceError(ValueError): pass
class AmbiguousCustomer(FinanceError):
    def __init__(self, names): super().__init__("ambiguous customer"); self.names = names
class Overpayment(FinanceError):
    def __init__(self, owed): super().__init__("overpayment"); self.owed = owed

def today() -> date: return datetime.now(IST).date()
def normalize(name: str) -> str: return " ".join(name.casefold().split())

def _pos(v: int, label: str):
    if not isinstance(v, int) or isinstance(v, bool) or v <= 0: raise FinanceError(f"{label} must be a positive integer paise amount")

def find_customers(db: Session, biz: int, name: str) -> list[Customer]:
    n = normalize(name)
    return list(db.scalars(select(Customer).where(Customer.business_id == biz, Customer.normalized_name == n)))

def resolve_customer(db: Session, biz: int, name: str, create: bool = True) -> Customer | None:
    found = find_customers(db, biz, name)
    if found: return found[0]
    if not create: return None
    c = Customer(business_id=biz, name=name.strip(), normalized_name=normalize(name))
    db.add(c); db.flush(); return c

def sale_paid(db: Session, sale_id: int) -> int:
    return db.scalar(select(func.coalesce(func.sum(PaymentAllocation.allocated_amount_paise), 0))
                     .where(PaymentAllocation.sale_id == sale_id))

def outstanding(db: Session, customer_id: int) -> int:
    total = db.scalar(select(func.coalesce(func.sum(Sale.total_amount_paise), 0)).where(Sale.customer_id == customer_id))
    paid = db.scalar(select(func.coalesce(func.sum(PaymentAllocation.allocated_amount_paise), 0))
                     .join(Sale, Sale.id == PaymentAllocation.sale_id).where(Sale.customer_id == customer_id))
    return total - paid

def _audit(db, kind, tid, action, new): db.add(AuditLog(transaction_type=kind, transaction_id=tid, action=action, updated_values=new))

def record_sale(db: Session, biz: int, key: str, total: int, received: int = 0,
                customer_name: str | None = None, description: str | None = None, on: date | None = None) -> Sale:
    """Atomic: sale + optional payment + allocation. Idempotent on key."""
    existing = db.scalar(select(Sale).where(Sale.business_id == biz, Sale.idempotency_key == key))
    if existing: return existing
    _pos(total, "total")
    if received < 0 or received > total: raise FinanceError("received must be between 0 and total")
    if received < total and not customer_name: raise FinanceError("credit sale needs a named customer")
    cust = resolve_customer(db, biz, customer_name) if customer_name else None
    d = on or today()
    sale = Sale(business_id=biz, customer_id=cust.id if cust else None, description=description,
                total_amount_paise=total, transaction_date=d, idempotency_key=key)
    db.add(sale); db.flush()
    if received > 0:
        p = Payment(business_id=biz, customer_id=cust.id if cust else None, amount_paise=received,
                    payment_date=d, idempotency_key=key + ":p")
        db.add(p); db.flush()
        db.add(PaymentAllocation(payment_id=p.id, sale_id=sale.id, allocated_amount_paise=received))
    _audit(db, "sale", sale.id, "create", {"total": total, "received": received})
    db.commit(); return sale

def record_expense(db: Session, biz: int, key: str, amount: int, description: str | None = None,
                   category: str | None = None, on: date | None = None) -> Expense:
    existing = db.scalar(select(Expense).where(Expense.business_id == biz, Expense.idempotency_key == key))
    if existing: return existing
    _pos(amount, "amount")
    e = Expense(business_id=biz, amount_paise=amount, description=description, category=category,
                transaction_date=on or today(), idempotency_key=key)
    db.add(e); db.flush(); _audit(db, "expense", e.id, "create", {"amount": amount}); db.commit(); return e

def record_payment(db: Session, biz: int, key: str, customer_id: int, amount: int, on: date | None = None) -> Payment:
    """Allocates oldest-first against unpaid sales. Never creates a sale."""
    existing = db.scalar(select(Payment).where(Payment.business_id == biz, Payment.idempotency_key == key))
    if existing: return existing
    _pos(amount, "amount")
    owed = outstanding(db, customer_id)
    if amount > owed: raise Overpayment(owed)
    p = Payment(business_id=biz, customer_id=customer_id, amount_paise=amount, payment_date=on or today(), idempotency_key=key)
    db.add(p); db.flush()
    left = amount
    for s in db.scalars(select(Sale).where(Sale.customer_id == customer_id).order_by(Sale.transaction_date, Sale.id)):
        if left == 0: break
        room = s.total_amount_paise - sale_paid(db, s.id)
        take = min(room, left)
        if take > 0:
            db.add(PaymentAllocation(payment_id=p.id, sale_id=s.id, allocated_amount_paise=take)); db.flush(); left -= take
    _audit(db, "payment", p.id, "create", {"amount": amount}); db.commit(); return p

def period(kind: str, ref: date | None = None) -> tuple[date, date]:
    ref = ref or today()
    if kind == "day": return ref, ref
    if kind == "week":
        start = ref - timedelta(days=ref.weekday()); return start, start + timedelta(days=6)
    if kind == "month":
        start = ref.replace(day=1); nxt = (start + timedelta(days=32)).replace(day=1); return start, nxt - timedelta(days=1)
    raise FinanceError("unknown period")

def repeat_customers(db: Session, biz: int, start: date, end: date) -> int:
    """Unique customers with a sale in [start,end] AND a sale before start. Anonymous sales ignored."""
    in_period = select(Sale.customer_id).where(Sale.business_id == biz, Sale.customer_id.is_not(None),
                                               Sale.transaction_date.between(start, end)).distinct()
    before = select(Sale.customer_id).where(Sale.business_id == biz, Sale.customer_id.is_not(None),
                                            Sale.transaction_date < start).distinct()
    return len(set(db.scalars(in_period)) & set(db.scalars(before)))

def summary(db: Session, biz: int, start: date, end: date) -> dict:
    sales = db.scalar(select(func.coalesce(func.sum(Sale.total_amount_paise), 0)).where(Sale.business_id == biz, Sale.transaction_date.between(start, end)))
    recv = db.scalar(select(func.coalesce(func.sum(Payment.amount_paise), 0)).where(Payment.business_id == biz, Payment.payment_date.between(start, end)))
    exp = db.scalar(select(func.coalesce(func.sum(Expense.amount_paise), 0)).where(Expense.business_id == biz, Expense.transaction_date.between(start, end)))
    owed = sum(outstanding(db, c) for c in db.scalars(select(Customer.id).where(Customer.business_id == biz)))
    return {"sales_paise": sales, "received_paise": recv, "expenses_paise": exp,
            "recorded_cash_surplus_paise": recv - exp, "outstanding_paise": owed,
            "repeat_customers": repeat_customers(db, biz, start, end)}
