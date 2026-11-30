"""Quantities are stored as integer thousandths of a base unit (kg, l, piece, packet). No floats."""
from decimal import Decimal, InvalidOperation

_U = {"kg": ("kg", 1), "kilo": ("kg", 1), "kilos": ("kg", 1), "kilogram": ("kg", 1), "kilograms": ("kg", 1), "g": ("kg", Decimal("0.001")), "gram": ("kg", Decimal("0.001")), "grams": ("kg", Decimal("0.001")),
      "l": ("l", 1), "litre": ("l", 1), "litres": ("l", 1), "liter": ("l", 1), "liters": ("l", 1), "ml": ("l", Decimal("0.001")),
      "piece": ("piece", 1), "pieces": ("piece", 1), "pc": ("piece", 1), "pcs": ("piece", 1), "dozen": ("piece", 12),
      "packet": ("packet", 1), "packets": ("packet", 1), "pack": ("packet", 1)}
BASES = ("kg", "l", "piece", "packet")
MAX_MILLI = 1_000_000_000

def base_of(unit: str | None) -> str | None:
    u = _U.get((unit or "").strip().casefold()); return u[0] if u else None

def to_milli(qty, unit: str) -> tuple[int, str] | None:
    """(milli-units in base unit, base unit) or None when the unit is unknown / precision is lost / out of range."""
    u = _U.get((unit or "").strip().casefold())
    if not u: return None
    try: m = Decimal(str(qty)) * Decimal(u[1]) * 1000
    except InvalidOperation: return None
    if m <= 0 or m != m.to_integral_value() or m > MAX_MILLI: return None
    if u[0] in ("piece", "packet") and m % 1000: return None
    return int(m), u[0]

def fmt(milli: int, base: str) -> str:
    q = Decimal(milli) / 1000
    s = f"{q:f}".rstrip("0").rstrip(".") if "." in f"{q:f}" else f"{q:f}"
    return f"{s} {base}"
