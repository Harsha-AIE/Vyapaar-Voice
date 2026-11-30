from decimal import Decimal, InvalidOperation
from typing import Literal
from pydantic import BaseModel, ConfigDict, field_validator

INTENTS = ["RECORD_SALE", "RECORD_EXPENSE", "RECORD_PAYMENT", "RECORD_CREDIT_SALE", "GET_CUSTOMER_BALANCE", "GET_CUSTOMER_HISTORY",
           "GET_DAILY_SUMMARY", "GET_WEEKLY_SUMMARY", "GET_MONTHLY_SUMMARY", "GET_REPEAT_CUSTOMERS", "ADD_PRODUCT", "UPDATE_PRODUCT",
           "RECORD_STOCK_PURCHASE", "GET_INVENTORY", "GET_LOW_STOCK", "PREPARE_PAYMENT_REMINDER", "CORRECT_PENDING_TRANSACTION",
           "EDIT_TRANSACTION", "REVERSE_TRANSACTION", "CONFIRM", "CANCEL", "CHANGE_LANGUAGE", "VOICE_ONBOARDING", "VOICE_NAVIGATION",
           "HELP", "GET_PRICE", "SET_PRICE", "BUSINESS_QUERY", "UNKNOWN"]
Intent = Literal[tuple(INTENTS)]  # type: ignore[valid-type]
MAX_RUPEES = Decimal("10000000")

class ItemIn(BaseModel):
    model_config = ConfigDict(extra="ignore")
    name: str
    quantity: Decimal
    unit: str
    unit_price: Decimal | None = None
    line_total: Decimal | None = None

    @field_validator("unit_price", "line_total")
    @classmethod
    def _price(cls, v):
        if v is not None and (v <= 0 or v > MAX_RUPEES or v * 100 != (v * 100).to_integral_value()): raise ValueError("invalid line price")
        return v

    @field_validator("quantity")
    @classmethod
    def _q(cls, v: Decimal):
        if v <= 0 or v > Decimal("1000000"): raise ValueError("invalid quantity")
        return v

    @field_validator("name", "unit")
    @classmethod
    def _n(cls, v: str):
        v = " ".join(v.split())[:60]
        if not v: raise ValueError("empty")
        return v

class IntentResult(BaseModel):
    """Strict shape of the LLM output. Amounts are rupees (plain numbers) and converted to paise in code, never by the model."""
    model_config = ConfigDict(extra="ignore")
    intent: Intent
    language: str | None = None
    customer_name: str | None = None
    description: str | None = None
    total_amount: Decimal | None = None
    received_amount: Decimal | None = None
    amount: Decimal | None = None
    unit_price: Decimal | None = None
    payment_unclear: bool = False
    credit: bool = False
    query_kind: Literal["summary", "customer_history", "top_customers", "top_products", "expenses", "stock_value", "outstanding", "transactions"] | None = None
    old_amount: Decimal | None = None
    amount_field: Literal["total", "received"] | None = None
    period: Literal["day", "week", "month"] | None = None
    target_type: Literal["sale", "expense", "payment"] | None = None
    date_hint: Literal["today", "yesterday"] | None = None
    target_screen: Literal["dashboard", "transactions", "customers", "reports", "settings", "inventory"] | None = None
    target_language: Literal["en", "hi", "te", "ta", "kn"] | None = None
    product_name: str | None = None
    quantity: Decimal | None = None
    unit: str | None = None
    items: list[ItemIn] = []
    business_name: str | None = None
    missing_fields: list[str] = []
    ambiguities: list[str] = []

    @field_validator("total_amount", "received_amount", "amount", "old_amount", "unit_price")
    @classmethod
    def _money(cls, v: Decimal | None):
        if v is None:
            return None
        if v < 0 or v > MAX_RUPEES or (v * 100) != (v * 100).to_integral_value():
            raise ValueError("invalid rupee amount")
        return v

    @field_validator("payment_unclear", "credit", mode="before")
    @classmethod
    def _boolean(cls, v): return False if v is None else v

    @field_validator("items", "missing_fields", "ambiguities", mode="before")
    @classmethod
    def _arrays(cls, v): return [] if v is None else v

    @field_validator("quantity")
    @classmethod
    def _qty(cls, v: Decimal | None):
        if v is not None and (v <= 0 or v > Decimal("1000000")): raise ValueError("invalid quantity")
        return v

    @field_validator("customer_name", "description", "product_name", "business_name", "unit")
    @classmethod
    def _text(cls, v: str | None):
        if v is None:
            return None
        v = " ".join(v.split())[:80]
        return v or None

def to_paise(v: Decimal | None) -> int | None:
    try:
        return None if v is None else int((v * 100).to_integral_exact())
    except InvalidOperation:
        return None
