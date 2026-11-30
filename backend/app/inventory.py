"""Lightweight inventory. Stock is derived from movements; a stock purchase books exactly one Expense (no double counting)."""
from datetime import date, datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from .db import Expense, Product, StockMovement
from .errors import FinanceError, StockError
from .units import BASES
from .util import audit, normalize, today

def price_total(qty_milli: int, price_paise: int) -> int:
    if not isinstance(qty_milli, int) or qty_milli <= 0 or not isinstance(price_paise, int) or not 0 < price_paise <= 1_000_000_000:
        raise FinanceError("quantity and price must be positive")
    total = int((Decimal(qty_milli) * price_paise / 1000).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    if not 0 < total <= 1_000_000_000: raise FinanceError("line total out of range")
    return total

def _now(): return datetime.now(timezone.utc)

def find_product(db: Session, biz: int, name: str) -> Product | None:
    return db.scalar(select(Product).where(Product.business_id == biz, Product.normalized_name == normalize(name)))

def stock_level(db: Session, pid: int) -> int:
    return db.scalar(select(func.coalesce(func.sum(StockMovement.quantity_milli), 0)).where(StockMovement.product_id == pid, StockMovement.voided_at.is_(None)))

def _clean_name(name: str) -> str:
    n = " ".join((name or "").split())[:60]
    if not n or not any(c.isalpha() for c in n): raise FinanceError("product name is required")
    return n

def _create(db, biz, name, unit, low_milli=None, opening_milli=0, key=None, selling_price=None) -> Product:
    if unit not in BASES: raise FinanceError("unit must be one of " + ", ".join(BASES))
    if selling_price is not None and not 0 < selling_price <= 1_000_000_000: raise FinanceError("invalid selling price")
    if low_milli is not None and low_milli < 0: raise FinanceError("low-stock threshold cannot be negative")
    if opening_milli < 0: raise FinanceError("opening stock cannot be negative")
    name = _clean_name(name)
    if find_product(db, biz, name): raise FinanceError("product already exists")
    p = Product(business_id=biz, name=name, normalized_name=normalize(name), unit=unit, low_stock_milli=low_milli, selling_price_paise=selling_price)
    db.add(p); db.flush()
    if opening_milli > 0:
        db.add(StockMovement(business_id=biz, product_id=p.id, kind="opening", quantity_milli=opening_milli, idempotency_key=f"{key or 'p' + str(p.id)}:open"))
    audit(db, "product", p.id, "create", {"name": p.name, "unit": unit, "opening": opening_milli})
    return p

def create_product(db: Session, biz: int, name: str, unit: str, low_milli: int | None = None, opening_milli: int = 0, key: str | None = None, selling_price: int | None = None) -> Product:
    if key:
        dup = db.scalar(select(StockMovement).where(StockMovement.business_id == biz, StockMovement.idempotency_key == f"{key}:open"))
        if dup: return db.get(Product, dup.product_id)
        existing = find_product(db, biz, name)
        if existing and opening_milli == 0 and key.endswith(":prod"): return existing  # idempotent replay of a product without opening stock
    try:
        p = _create(db, biz, name, unit, low_milli, opening_milli, key, selling_price); db.commit(); return p
    except Exception:
        db.rollback(); raise

def update_product(db: Session, biz: int, pid: int, name: str | None = None, low_milli: int | None = None, clear_threshold: bool = False, selling_price: int | None = None, set_price: bool = False) -> Product:
    p = db.get(Product, pid)
    if not p or p.business_id != biz: raise FinanceError("product not found")
    old = {"name": p.name, "low": p.low_stock_milli, "selling_price": p.selling_price_paise}
    if set_price:
        if selling_price is not None and not 0 < selling_price <= 1_000_000_000: raise FinanceError("invalid selling price")
        p.selling_price_paise = selling_price
    if name is not None:
        n = _clean_name(name); other = find_product(db, biz, n)
        if other and other.id != p.id: raise FinanceError("product already exists")
        p.name, p.normalized_name = n, normalize(n)
    if clear_threshold: p.low_stock_milli = None
    elif low_milli is not None:
        if low_milli < 0: raise FinanceError("low-stock threshold cannot be negative")
        p.low_stock_milli = low_milli
    audit(db, "product", p.id, "edit", {"name": p.name, "low": p.low_stock_milli, "selling_price": p.selling_price_paise}, old); db.commit(); return p

def _purchase(db, biz, key, name, qty_milli, base_unit, cost_paise, on=None):
    dup = db.scalar(select(StockMovement).where(StockMovement.business_id == biz, StockMovement.idempotency_key == key))
    if dup: return dup
    if not 0 < qty_milli <= 1_000_000_000 or not 0 < cost_paise <= 1_000_000_000: raise FinanceError("quantity or cost out of range")
    p = find_product(db, biz, name)
    if p and p.unit != base_unit: raise StockError("unit_mismatch", p.name, p.unit)
    if not p: p = _create(db, biz, name, base_unit, key=key)
    exp = Expense(business_id=biz, category="stock", description=p.name, amount_paise=cost_paise, transaction_date=on or today(), idempotency_key=key + ":exp")
    db.add(exp); db.flush()
    mv = StockMovement(business_id=biz, product_id=p.id, kind="purchase", quantity_milli=qty_milli, total_cost_paise=cost_paise, expense_id=exp.id, idempotency_key=key)
    db.add(mv); db.flush()
    audit(db, "expense", exp.id, "create", {"amount": cost_paise, "stock_product": p.id, "qty_milli": qty_milli})
    return mv

def purchase(db: Session, biz: int, key: str, name: str, qty_milli: int, base_unit: str, cost_paise: int, on: date | None = None) -> StockMovement:
    try:
        mv = _purchase(db, biz, key, name, qty_milli, base_unit, cost_paise, on)
        db.commit(); return mv
    except Exception:
        db.rollback(); raise

def purchase_batch(db, biz, key, items):
    if not items or len(items) > 30: raise FinanceError("provide 1 to 30 stock items")
    try:
        rows = [_purchase(db, biz, f"{key}:{i}", it["name"], it["qty_milli"], it["unit"], it["line_paise"]) for i,it in enumerate(items)]
        db.commit(); return rows
    except Exception:
        db.rollback(); raise

def quote_sale(db, biz, items):
    """Return copied lines with server-calculated amounts. Missing prices remain unknown, never zero."""
    out = []
    for item in items:
        it = dict(item)
        p = find_product(db, biz, it["name"])
        if not p: raise StockError("untracked", it["name"], it["unit"])
        if p.unit != it["unit"]: raise StockError("unit_mismatch", p.name, p.unit)
        rate = it.get("unit_price_paise")
        line = it.get("line_paise")
        if line is None:
            rate = rate if rate is not None else p.selling_price_paise
            if rate is not None: line = price_total(it["qty_milli"], rate)
        elif rate is not None and line != price_total(it["qty_milli"], rate): raise FinanceError("line price and unit price disagree")
        out.append({**it, "name": p.name, "line_paise": line, "unit_price_paise": rate})
    return out

def adjust(db: Session, biz: int, key: str, pid: int, delta_milli: int, note: str | None = None) -> StockMovement:
    dup = db.scalar(select(StockMovement).where(StockMovement.business_id == biz, StockMovement.idempotency_key == key))
    if dup: return dup
    p = db.get(Product, pid)
    if not p or p.business_id != biz: raise FinanceError("product not found")
    if delta_milli == 0: raise FinanceError("adjustment cannot be zero")
    have = stock_level(db, pid)
    if have + delta_milli < 0: raise StockError("negative", p.name, p.unit, have)
    mv = StockMovement(business_id=biz, product_id=pid, kind="adjustment", quantity_milli=delta_milli, note=(note or "")[:120] or None, idempotency_key=key)
    db.add(mv); audit(db, "stock", pid, "adjust", {"delta_milli": delta_milli, "note": note}); db.commit(); return mv

def _aggregate(items: list[dict]) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for it in items:
        if not isinstance(it.get("qty_milli"), int) or not 0 < it["qty_milli"] <= 1_000_000_000: raise FinanceError("invalid item quantity")
        k = normalize(it["name"]); cur = out.setdefault(k, {"name": it["name"], "qty_milli": 0, "unit": it["unit"]})
        if cur["unit"] != it["unit"]: raise StockError("unit_mismatch", it["name"], cur["unit"])
        cur["qty_milli"] += it["qty_milli"]
        if "line_paise" not in cur: cur["line_paise"] = 0
        cur["line_paise"] = None if cur["line_paise"] is None or it.get("line_paise") is None else cur["line_paise"] + it["line_paise"]
    return out

def check_items(db: Session, biz: int, items: list[dict]) -> StockError | None:
    """Validate sale items against tracked products. Named items missing from the catalogue are rejected."""
    try:
        for it in _aggregate(items).values():
            p = find_product(db, biz, it["name"])
            if not p: return StockError("untracked", it["name"], it["unit"])
            if p.unit != it["unit"]: return StockError("unit_mismatch", p.name, p.unit)
            have = stock_level(db, p.id)
            if have < it["qty_milli"]: return StockError("insufficient", p.name, p.unit, have)
    except StockError as e:
        return e
    return None

def apply_sale_items(db: Session, biz: int, sale_id: int, key: str, items: list[dict]) -> None:
    err = check_items(db, biz, items)
    if err: raise err
    for i, it in enumerate(_aggregate(items).values()):
        p = find_product(db, biz, it["name"])
        if p: db.add(StockMovement(business_id=biz, product_id=p.id, kind="sale", quantity_milli=-it["qty_milli"], sale_id=sale_id, sale_line_paise=it.get("line_paise"), idempotency_key=f"{key}:i{i}"))

def void_for_sale(db: Session, sale_id: int) -> None:
    for mv in db.scalars(select(StockMovement).where(StockMovement.sale_id == sale_id, StockMovement.voided_at.is_(None))): mv.voided_at = _now()

def void_for_expense(db: Session, expense_id: int) -> None:
    mv = db.scalar(select(StockMovement).where(StockMovement.expense_id == expense_id, StockMovement.voided_at.is_(None)))
    if not mv: return
    p = db.get(Product, mv.product_id); have = stock_level(db, mv.product_id)
    if have - mv.quantity_milli < 0: raise StockError("negative", p.name, p.unit, have)   # stock already sold/used
    mv.voided_at = _now()

def sync_expense_cost(db: Session, expense_id: int, new_cost: int) -> None:
    mv = db.scalar(select(StockMovement).where(StockMovement.expense_id == expense_id, StockMovement.voided_at.is_(None)))
    if mv: mv.total_cost_paise = new_cost

def products_with_levels(db: Session, biz: int) -> list[dict]:
    out = []
    for p in db.scalars(select(Product).where(Product.business_id == biz).order_by(Product.name)):
        lvl = stock_level(db, p.id)
        latest = db.scalar(select(StockMovement).where(StockMovement.business_id == biz, StockMovement.product_id == p.id, StockMovement.kind == "purchase", StockMovement.voided_at.is_(None)).order_by(StockMovement.id.desc()).limit(1))
        cost = int((Decimal(latest.total_cost_paise) * 1000 / latest.quantity_milli).quantize(Decimal("1"), rounding=ROUND_HALF_UP)) if latest and latest.total_cost_paise is not None else None
        out.append({"id": p.id, "name": p.name, "unit": p.unit, "level_milli": lvl, "low_stock_milli": p.low_stock_milli,
                    "selling_price_paise": p.selling_price_paise, "purchase_price_paise": cost,
                    "is_low": lvl <= (p.low_stock_milli or 0)})
    return out

def movements(db: Session, biz: int, pid: int, limit: int = 100) -> list[dict]:
    p = db.get(Product, pid)
    if not p or p.business_id != biz: raise FinanceError("product not found")
    rows = db.scalars(select(StockMovement).where(StockMovement.product_id == pid).order_by(StockMovement.id.desc()).limit(limit))
    return [{"id": m.id, "kind": m.kind, "quantity_milli": m.quantity_milli, "total_cost_paise": m.total_cost_paise, "sale_line_paise": m.sale_line_paise, "note": m.note,
             "voided": m.voided_at is not None, "created_at": m.created_at.isoformat()} for m in rows]
