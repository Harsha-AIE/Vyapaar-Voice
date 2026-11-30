import os
from datetime import date, datetime, timezone
from sqlalchemy import (CheckConstraint, Date, DateTime, ForeignKey, Integer, JSON, String,
                        UniqueConstraint, create_engine, event)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker

DB_URL = os.environ.get("DATABASE_URL", "sqlite:///./vyaparvoice.db")
engine = create_engine(DB_URL, connect_args={"check_same_thread": False} if DB_URL.startswith("sqlite") else {})
SessionLocal = sessionmaker(engine, expire_on_commit=False)

@event.listens_for(engine, "connect")
def _fk(dbapi_conn, _):
    if DB_URL.startswith("sqlite"):
        dbapi_conn.execute("PRAGMA foreign_keys=ON")

def now(): return datetime.now(timezone.utc)

class Base(DeclarativeBase): pass

class Business(Base):
    __tablename__ = "businesses"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), default="My Business")
    preferred_language: Mapped[str] = mapped_column(String(4), default="en")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

class Customer(Base):
    __tablename__ = "customers"
    __table_args__ = (UniqueConstraint("business_id", "normalized_name"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    business_id: Mapped[int] = mapped_column(ForeignKey("businesses.id"), index=True)
    name: Mapped[str] = mapped_column(String(120))
    normalized_name: Mapped[str] = mapped_column(String(120), index=True)
    phone: Mapped[str | None] = mapped_column(String(20), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

class Sale(Base):
    __tablename__ = "sales"
    __table_args__ = (CheckConstraint("total_amount_paise > 0"), UniqueConstraint("business_id", "idempotency_key"))
    id: Mapped[int] = mapped_column(primary_key=True)
    business_id: Mapped[int] = mapped_column(ForeignKey("businesses.id"), index=True)
    customer_id: Mapped[int | None] = mapped_column(ForeignKey("customers.id"), index=True, nullable=True)
    description: Mapped[str | None] = mapped_column(String(200), nullable=True)
    total_amount_paise: Mapped[int] = mapped_column(Integer)
    transaction_date: Mapped[date] = mapped_column(Date, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    idempotency_key: Mapped[str] = mapped_column(String(80))
    voided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

class Expense(Base):
    __tablename__ = "expenses"
    __table_args__ = (CheckConstraint("amount_paise > 0"), UniqueConstraint("business_id", "idempotency_key"))
    id: Mapped[int] = mapped_column(primary_key=True)
    business_id: Mapped[int] = mapped_column(ForeignKey("businesses.id"), index=True)
    category: Mapped[str | None] = mapped_column(String(60), nullable=True)
    description: Mapped[str | None] = mapped_column(String(200), nullable=True)
    amount_paise: Mapped[int] = mapped_column(Integer)
    transaction_date: Mapped[date] = mapped_column(Date, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    idempotency_key: Mapped[str] = mapped_column(String(80))
    voided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

class Payment(Base):
    __tablename__ = "payments"
    __table_args__ = (CheckConstraint("amount_paise > 0"), UniqueConstraint("business_id", "idempotency_key"))
    id: Mapped[int] = mapped_column(primary_key=True)
    business_id: Mapped[int] = mapped_column(ForeignKey("businesses.id"), index=True)
    customer_id: Mapped[int | None] = mapped_column(ForeignKey("customers.id"), index=True, nullable=True)
    amount_paise: Mapped[int] = mapped_column(Integer)
    payment_date: Mapped[date] = mapped_column(Date, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    idempotency_key: Mapped[str] = mapped_column(String(80))
    voided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    allocations: Mapped[list["PaymentAllocation"]] = relationship(back_populates="payment")

class PaymentAllocation(Base):
    __tablename__ = "payment_allocations"
    __table_args__ = (CheckConstraint("allocated_amount_paise > 0"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    payment_id: Mapped[int] = mapped_column(ForeignKey("payments.id"), index=True)
    sale_id: Mapped[int] = mapped_column(ForeignKey("sales.id"), index=True)
    allocated_amount_paise: Mapped[int] = mapped_column(Integer)
    payment: Mapped[Payment] = relationship(back_populates="allocations")

class VoiceSession(Base):
    __tablename__ = "voice_sessions"
    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    business_id: Mapped[int] = mapped_column(ForeignKey("businesses.id"))
    language: Mapped[str] = mapped_column(String(4), default="en")
    current_state: Mapped[str] = mapped_column(String(40), default="IDLE")
    pending_transaction: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

class AuditLog(Base):
    __tablename__ = "transaction_audit_logs"
    id: Mapped[int] = mapped_column(primary_key=True)
    transaction_type: Mapped[str] = mapped_column(String(20))
    transaction_id: Mapped[int] = mapped_column(Integer)
    action: Mapped[str] = mapped_column(String(20))
    previous_values: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    updated_values: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    business_id: Mapped[int] = mapped_column(ForeignKey("businesses.id"), index=True)
    phone: Mapped[str] = mapped_column(String(15), unique=True)
    secret_hash: Mapped[str] = mapped_column(String(200))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

class Product(Base):
    __tablename__ = "products"
    __table_args__ = (UniqueConstraint("business_id", "normalized_name"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    business_id: Mapped[int] = mapped_column(ForeignKey("businesses.id"), index=True)
    name: Mapped[str] = mapped_column(String(60))
    normalized_name: Mapped[str] = mapped_column(String(60))
    unit: Mapped[str] = mapped_column(String(10))                       # base unit: kg | l | piece | packet
    low_stock_milli: Mapped[int | None] = mapped_column(Integer, nullable=True)
    selling_price_paise: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

class StockMovement(Base):
    """Signed quantity in thousandths of the product's base unit. Current stock = sum of non-voided movements."""
    __tablename__ = "stock_movements"
    __table_args__ = (UniqueConstraint("business_id", "idempotency_key"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    business_id: Mapped[int] = mapped_column(ForeignKey("businesses.id"), index=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), index=True)
    kind: Mapped[str] = mapped_column(String(12))                       # opening | purchase | adjustment | sale
    quantity_milli: Mapped[int] = mapped_column(Integer)
    total_cost_paise: Mapped[int | None] = mapped_column(Integer, nullable=True)
    sale_line_paise: Mapped[int | None] = mapped_column(Integer, nullable=True)
    expense_id: Mapped[int | None] = mapped_column(ForeignKey("expenses.id"), nullable=True, index=True)
    sale_id: Mapped[int | None] = mapped_column(ForeignKey("sales.id"), nullable=True, index=True)
    note: Mapped[str | None] = mapped_column(String(120), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    idempotency_key: Mapped[str] = mapped_column(String(100))
    voided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

class PaymentReminder(Base):
    """status: prepared | share_initiated. Never 'sent'/'delivered': delivery is not observable without a messaging API."""
    __tablename__ = "payment_reminders"
    id: Mapped[int] = mapped_column(primary_key=True)
    business_id: Mapped[int] = mapped_column(ForeignKey("businesses.id"), index=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id"), index=True)
    amount_due_paise: Mapped[int] = mapped_column(Integer)
    language: Mapped[str] = mapped_column(String(4))
    text: Mapped[str] = mapped_column(String(600))
    status: Mapped[str] = mapped_column(String(20), default="prepared")
    channel: Mapped[str | None] = mapped_column(String(12), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    share_initiated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

class TurnLog(Base):
    """Request-level idempotency: a repeated (session_id, request_id) replays the stored response."""
    __tablename__ = "voice_turn_log"
    __table_args__ = (UniqueConstraint("session_id", "request_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[str] = mapped_column(String(40), index=True)
    request_id: Mapped[str] = mapped_column(String(80))
    response: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

def _upgrade(bind):
    """Idempotent in-place schema upgrade for databases created by earlier versions (no data is touched)."""
    from sqlalchemy import inspect, text
    insp = inspect(bind)
    with bind.begin() as c:
        if "products" in insp.get_table_names():
            existing = {col["name"] for col in insp.get_columns("products")}
            for name in ("selling_price_paise",):
                if name not in existing: c.execute(text(f"ALTER TABLE products ADD COLUMN {name} INTEGER"))
        if "stock_movements" in insp.get_table_names() and "sale_line_paise" not in {col["name"] for col in insp.get_columns("stock_movements")}:
            c.execute(text("ALTER TABLE stock_movements ADD COLUMN sale_line_paise INTEGER"))
        for table in ("sales", "expenses", "payments"):
            if table in insp.get_table_names() and "voided_at" not in {col["name"] for col in insp.get_columns(table)}:
                c.execute(text(f"ALTER TABLE {table} ADD COLUMN voided_at DATETIME"))

def init_db(bind=None):
    bind = bind or engine
    Base.metadata.create_all(bind)
    _upgrade(bind)
    with SessionLocal() as s:
        if not s.get(Business, 1):
            s.add(Business(id=1)); s.commit()
