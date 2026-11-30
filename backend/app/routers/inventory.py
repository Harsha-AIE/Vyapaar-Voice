import uuid
from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from app import inventory as INV
from app.db import Product, User
from app.deps import current_user, get_db
from app.errors import FinanceError
from app.routers._common import fin_http
from app.units import BASES, base_of, to_milli

router = APIRouter()

def _view(r: dict) -> dict:
    return {"id": r["id"], "name": r["name"], "unit": r["unit"], "level": r["level_milli"] / 1000,
            "lowStockThreshold": None if r["low_stock_milli"] is None else r["low_stock_milli"] / 1000, "isLow": r["is_low"], "sellingPrice": None if r["selling_price_paise"] is None else r["selling_price_paise"] / 100,
            "purchasePrice": None if r["purchase_price_paise"] is None else r["purchase_price_paise"] / 100}

def _milli(qty: Decimal, unit: str, what: str) -> int:
    r = to_milli(qty, unit)
    if not r or r[1] != unit: raise HTTPException(400, f"{what} must be a positive number in {unit} with at most 3 decimals")
    return r[0]

def _own(db: Session, biz: int, pid: int) -> Product:
    p = db.get(Product, pid)
    if not p or p.business_id != biz: raise HTTPException(404, "product not found")
    return p

def _price(v):
    if v is None: return None
    if not 0 < v <= 10_000_000 or v * 100 != (v * 100).to_integral_value(): raise HTTPException(400, "price must be positive rupees with up to 2 decimals")
    return int(v * 100)

class ProductIn(BaseModel):
    selling_price: Decimal | None = None
    name: str
    unit: str
    opening_quantity: Decimal | None = None
    low_stock_threshold: Decimal | None = None
    request_id: str | None = None

class ProductPatch(BaseModel):
    selling_price: Decimal | None = None
    name: str | None = None
    low_stock_threshold: Decimal | None = None

class MovementIn(BaseModel):
    product_id: int
    kind: str                       # purchase | adjustment
    quantity: Decimal               # purchase: > 0; adjustment: signed
    unit: str | None = None         # any alias (g, kilo, ...) converted to the product's unit
    cost: Decimal | None = None     # rupees paid; purchase only
    note: str | None = None
    request_id: str                 # idempotency key

@router.get("/products")
def products(u: User = Depends(current_user), db: Session = Depends(get_db)):
    return [_view(r) for r in INV.products_with_levels(db, u.business_id)]

@router.post("/products", status_code=201)
def add_product(body: ProductIn, u: User = Depends(current_user), db: Session = Depends(get_db)):
    unit = base_of(body.unit)
    if unit not in BASES: raise HTTPException(400, "unit must be kg, l, piece or packet")
    opening = _milli(body.opening_quantity, unit, "opening quantity") if body.opening_quantity else 0
    low = _milli(body.low_stock_threshold, unit, "low-stock threshold") if body.low_stock_threshold else None
    try: p = INV.create_product(db, u.business_id, body.name, unit, low, opening, f"api:{body.request_id}" if body.request_id else uuid.uuid4().hex, _price(body.selling_price))
    except FinanceError as e: raise fin_http(e)
    return next(_view(r) for r in INV.products_with_levels(db, u.business_id) if r["id"] == p.id)

@router.get("/products/{pid}")
def product(pid: int, u: User = Depends(current_user), db: Session = Depends(get_db)):
    _own(db, u.business_id, pid)
    return next(_view(r) for r in INV.products_with_levels(db, u.business_id) if r["id"] == pid)

@router.patch("/products/{pid}")
def patch_product(pid: int, body: ProductPatch, u: User = Depends(current_user), db: Session = Depends(get_db)):
    p = _own(db, u.business_id, pid)
    clear = "low_stock_threshold" in body.model_fields_set and body.low_stock_threshold is None
    low = _milli(body.low_stock_threshold, p.unit, "low-stock threshold") if body.low_stock_threshold else None
    try: INV.update_product(db, u.business_id, pid, body.name, low, clear, _price(body.selling_price), "selling_price" in body.model_fields_set)
    except FinanceError as e: raise fin_http(e)
    return next(_view(r) for r in INV.products_with_levels(db, u.business_id) if r["id"] == pid)

@router.get("/products/{pid}/movements")
def product_movements(pid: int, u: User = Depends(current_user), db: Session = Depends(get_db)):
    _own(db, u.business_id, pid)
    return [{**m, "quantity": m["quantity_milli"] / 1000, "totalCost": None if m["total_cost_paise"] is None else m["total_cost_paise"] / 100} for m in INV.movements(db, u.business_id, pid)]

@router.post("/inventory/movements", status_code=201)
def add_movement(body: MovementIn, u: User = Depends(current_user), db: Session = Depends(get_db)):
    p = _own(db, u.business_id, body.product_id)
    unit = body.unit or p.unit
    sign = -1 if body.quantity < 0 else 1
    r = to_milli(abs(body.quantity), unit)
    if not r: raise HTTPException(400, "quantity must be a positive number with at most 3 decimals after unit conversion")
    if r[1] != p.unit: raise HTTPException(409, f"{p.name} is tracked in {p.unit}; {unit} is a different kind of unit")
    key = f"api:{body.request_id}"
    try:
        if body.kind == "purchase":
            if sign < 0: raise HTTPException(400, "a purchase quantity must be positive")
            if body.cost is None or body.cost <= 0 or body.cost * 100 != (body.cost * 100).to_integral_value(): raise HTTPException(400, "cost in rupees (max 2 decimals) is required")
            mv = INV.purchase(db, u.business_id, key, p.name, r[0], p.unit, int(body.cost * 100))
        elif body.kind == "adjustment":
            mv = INV.adjust(db, u.business_id, key, p.id, sign * r[0], body.note)
        else: raise HTTPException(400, "kind must be purchase or adjustment")
    except FinanceError as e: raise fin_http(e)
    return {"id": mv.id, "product": next(_view(x) for x in INV.products_with_levels(db, u.business_id) if x["id"] == p.id)}

@router.get("/inventory/summary")
def summary(u: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = [_view(r) for r in INV.products_with_levels(db, u.business_id)]
    return {"products": rows, "lowStockCount": sum(1 for r in rows if r["isLow"])}

@router.get("/inventory/low-stock")
def low_stock(u: User = Depends(current_user), db: Session = Depends(get_db)):
    return [_view(r) for r in INV.products_with_levels(db, u.business_id) if r["is_low"]]
