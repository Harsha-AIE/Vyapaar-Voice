from datetime import timedelta
from decimal import Decimal
import re
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app import finance as F, inventory as INV
from app.db import Customer, Expense, Payment, Sale, User, StockMovement, Product
from app.deps import current_user, get_db
from app.errors import FinanceError
from app.routers._common import fin_http
from app.util import normalize

router = APIRouter()
def rup(p: int) -> float: return p / 100

def txns(db: Session, biz: int, limit: int = 200) -> list[dict]:
    names = {c.id: c.name for c in db.scalars(select(Customer).where(Customer.business_id == biz))}
    out = []
    lines = {}
    for mv, p in db.execute(select(StockMovement, Product).join(Product, Product.id == StockMovement.product_id).where(StockMovement.business_id == biz, Product.business_id == biz, StockMovement.kind == "sale", StockMovement.voided_at.is_(None))):
        lines.setdefault(mv.sale_id, []).append({"name": p.name, "quantity": -mv.quantity_milli / 1000, "unit": p.unit, "lineTotal": None if mv.sale_line_paise is None else rup(mv.sale_line_paise)})
    for s in db.scalars(select(Sale).where(Sale.business_id == biz, Sale.voided_at.is_(None))):
        paid = F.sale_paid(db, s.id)
        out.append({"id": f"sale:{s.id}", "type": "sale", "amount": rup(s.total_amount_paise), "amountReceived": rup(paid), "customerId": str(s.customer_id) if s.customer_id else None,
                    "customerName": names.get(s.customer_id), "note": s.description, "items": lines.get(s.id, []),
                    "paymentStatus": "paid" if paid >= s.total_amount_paise else ("partial" if paid else "credit"), "createdAt": s.created_at.isoformat()})
    for e in db.scalars(select(Expense).where(Expense.business_id == biz, Expense.voided_at.is_(None))):
        out.append({"id": f"expense:{e.id}", "type": "expense", "amount": rup(e.amount_paise), "note": e.description, "createdAt": e.created_at.isoformat()})
    for p in db.scalars(select(Payment).where(Payment.business_id == biz, Payment.voided_at.is_(None))):
        if p.idempotency_key.endswith(":p"): continue
        out.append({"id": f"payment:{p.id}", "type": "customer_payment", "amount": rup(p.amount_paise), "customerId": str(p.customer_id), "customerName": names.get(p.customer_id), "createdAt": p.created_at.isoformat()})
    return sorted(out, key=lambda x: x["createdAt"], reverse=True)[:limit]

def customer_view(db: Session, c: Customer) -> dict:
    sales = list(db.scalars(select(Sale).where(Sale.customer_id == c.id, Sale.voided_at.is_(None)).order_by(Sale.transaction_date)))
    days = {s.transaction_date for s in sales}
    return {"id": str(c.id), "name": c.name, "phone": c.phone, "totalPurchases": rup(sum(s.total_amount_paise for s in sales)), "visitCount": len(days),
            "outstandingBalance": rup(F.outstanding(db, c.id)), "lastVisit": sales[-1].transaction_date.isoformat() if sales else "", "isReturning": len(days) > 1}

def _own_customer(db: Session, biz: int, cid: int) -> Customer:
    c = db.get(Customer, cid)
    if not c or c.business_id != biz: raise HTTPException(404, "customer not found")   # same answer for "other business" and "missing"
    return c

@router.get("/transactions")
def list_transactions(u: User = Depends(current_user), db: Session = Depends(get_db)): return txns(db, u.business_id)

class EditBody(BaseModel):
    amount: Decimal

@router.patch("/transactions/{tid}")
def edit_transaction(tid: str, body: EditBody, u: User = Depends(current_user), db: Session = Depends(get_db)):
    kind, _, num = tid.partition(":")
    if kind != "expense" or not num.isdigit(): raise HTTPException(400, "only expenses can be edited")
    if not 0 < body.amount <= 10_000_000 or body.amount * 100 != (body.amount * 100).to_integral_value(): raise HTTPException(400, "amount must be positive rupees with up to 2 decimals")
    try: F.edit_expense(db, u.business_id, int(num), int(body.amount * 100))
    except FinanceError as e: raise fin_http(e)
    return {"id": tid, "amount": float(body.amount)}

@router.post("/transactions/{tid}/reverse")
def reverse_transaction(tid: str, u: User = Depends(current_user), db: Session = Depends(get_db)):
    kind, _, num = tid.partition(":")
    if not num.isdigit(): raise HTTPException(400, "bad transaction id")
    try: F.void_transaction(db, u.business_id, kind, int(num))
    except FinanceError as e:
        if "not found" in str(e): raise HTTPException(404, str(e))
        raise HTTPException(409, str(e))
    return {"id": tid, "reversed": True}

def _phone(v: str | None) -> str | None:
    if v is None or v.strip() == "": return None
    d = re.sub(r"[\s\-+()]", "", v)
    if not d.isdigit() or not 10 <= len(d) <= 15: raise HTTPException(400, "phone must be 10-15 digits")
    return d

def _cname(v: str) -> str:
    n = " ".join((v or "").split())[:60]
    if not any(c.isalpha() for c in n) or any(c.isdigit() for c in n): raise HTTPException(400, "customer name is required (letters only)")
    return n

class CustomerIn(BaseModel):
    name: str
    phone: str | None = None

class CustomerPatch(BaseModel):
    name: str | None = None
    phone: str | None = None

@router.get("/customers")
def customers(u: User = Depends(current_user), db: Session = Depends(get_db)):
    return [customer_view(db, c) for c in db.scalars(select(Customer).where(Customer.business_id == u.business_id).order_by(Customer.name))]

@router.post("/customers", status_code=201)
def create_customer(body: CustomerIn, u: User = Depends(current_user), db: Session = Depends(get_db)):
    n = _cname(body.name)
    if F.find_customers(db, u.business_id, n): raise HTTPException(409, "a customer with this name already exists")
    c = Customer(business_id=u.business_id, name=n, normalized_name=normalize(n), phone=_phone(body.phone)); db.add(c); db.commit()
    return customer_view(db, c)

@router.get("/customers/{cid}")
def customer(cid: int, u: User = Depends(current_user), db: Session = Depends(get_db)):
    c = _own_customer(db, u.business_id, cid)
    return {**customer_view(db, c), "transactions": [t for t in txns(db, u.business_id) if t.get("customerId") == str(cid)]}

@router.patch("/customers/{cid}")
def patch_customer(cid: int, body: CustomerPatch, u: User = Depends(current_user), db: Session = Depends(get_db)):
    c = _own_customer(db, u.business_id, cid)
    if body.name is not None:
        n = _cname(body.name); other = F.find_customers(db, u.business_id, n)
        if other and other[0].id != c.id: raise HTTPException(409, "a customer with this name already exists")
        c.name, c.normalized_name = n, normalize(n)
    if "phone" in body.model_fields_set: c.phone = _phone(body.phone)
    db.commit(); return customer_view(db, c)

def weekly(db: Session, biz: int) -> list[dict]:
    t0 = F.today(); pts = []
    for i in range(6, -1, -1):
        d = t0 - timedelta(days=i); s = F.summary(db, biz, d, d)
        pts.append({"day": d.strftime("%a"), "sales": rup(s["sales_paise"]), "expenses": rup(s["expenses_paise"])})
    return pts

@router.get("/dashboard")
def dashboard(u: User = Depends(current_user), db: Session = Depends(get_db)):
    biz = u.business_id
    d = F.summary(db, biz, *F.period("day")); w = F.summary(db, biz, *F.period("week"))
    low = [{"id": r["id"], "name": r["name"], "unit": r["unit"], "level": r["level_milli"] / 1000, "threshold": (r["low_stock_milli"] or 0) / 1000} for r in INV.products_with_levels(db, biz) if r["is_low"]]
    return {"todaySales": rup(d["sales_paise"]), "todayMoneyReceived": rup(d["received_paise"]), "todayExpenses": rup(d["expenses_paise"]),
            "recordedCashSurplus": rup(d["recorded_cash_surplus_paise"]), "outstandingCredit": rup(d["outstanding_paise"]), "returningCustomers": w["repeat_customers"],
            "transactions": txns(db, biz, 10), "customers": customers(u, db), "weekly": weekly(db, biz), "lowStock": low}

@router.get("/reports/summary")
def report(kind: str = "week", u: User = Depends(current_user), db: Session = Depends(get_db)):
    biz = u.business_id
    try: start, end = F.period(kind)
    except FinanceError as e: raise HTTPException(400, str(e))
    d = F.summary(db, biz, start, end)
    uniq = db.scalar(select(func.count(func.distinct(Sale.customer_id))).where(Sale.business_id == biz, Sale.voided_at.is_(None), Sale.transaction_date.between(start, end)))
    return {"totalSales": rup(d["sales_paise"]), "totalReceived": rup(d["received_paise"]), "totalExpenses": rup(d["expenses_paise"]),
            "outstandingCredit": rup(d["outstanding_paise"]), "recordedCashSurplus": rup(d["recorded_cash_surplus_paise"]),
            "uniqueCustomers": uniq, "returningCustomers": d["repeat_customers"], "weekly": weekly(db, biz)}
