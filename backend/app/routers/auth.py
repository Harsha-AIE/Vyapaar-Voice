import re
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, field_validator
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app import ratelimit
from app.config import LANGS
from app.db import Business, User
from app.deps import current_user, get_db
from app.security import TOKEN_TTL, hash_secret, make_token, verify_secret

router = APIRouter()
_DUMMY = hash_secret("dummy-pin-for-timing")

def _phone(v: str) -> str:
    d = re.sub(r"[\s\-+()]", "", v or "")
    if not d.isdigit() or not 10 <= len(d) <= 15: raise ValueError("phone must be 10-15 digits")
    return d

class RegisterBody(BaseModel):
    phone: str
    pin: str
    business_name: str
    language: str = "en"
    @field_validator("phone")
    @classmethod
    def _ph(cls, v: str): return _phone(v)

    @field_validator("pin")
    @classmethod
    def _pin(cls, v: str):
        if not re.fullmatch(r"\d{6}", v or "") or len(set(v)) == 1 or v in ("123456", "654321"): raise ValueError("PIN must be 6 digits and not trivially guessable")
        return v

    @field_validator("business_name")
    @classmethod
    def _name(cls, v: str):
        v = " ".join((v or "").split())[:60]
        if not any(c.isalpha() for c in v): raise ValueError("business name is required")
        return v

    @field_validator("language")
    @classmethod
    def _lang(cls, v: str):
        if v not in LANGS: raise ValueError("unsupported language")
        return v

class LoginBody(BaseModel):
    phone: str
    pin: str

    @field_validator("phone")
    @classmethod
    def _ph(cls, v: str): return _phone(v)

def _session(u: User, b: Business) -> dict:
    return {"token": make_token(u.id, u.business_id), "expiresIn": TOKEN_TTL, "business": {"id": b.id, "name": b.name, "language": b.preferred_language}}

@router.post("/auth/register", status_code=201)
def register(body: RegisterBody, request: Request, db: Session = Depends(get_db)):
    ip = request.client.host if request.client else "?"
    if ratelimit.register_hits.blocked(ip): raise HTTPException(429, "too many sign-ups from this address")
    ratelimit.register_hits.hit(ip)
    legacy = db.get(Business, 1)
    if legacy and not db.scalar(select(User).where(User.business_id == 1)):
        b = legacy                                     # first account adopts the pre-existing single-business data
        b.name, b.preferred_language = body.business_name, body.language
    else:
        b = Business(name=body.business_name, preferred_language=body.language); db.add(b); db.flush()
    u = User(business_id=b.id, phone=body.phone, secret_hash=hash_secret(body.pin)); db.add(u)
    try: db.commit()
    except IntegrityError:
        db.rollback(); raise HTTPException(409, "an account with this phone number already exists")
    return _session(u, b)

@router.post("/auth/login")
def login(body: LoginBody, db: Session = Depends(get_db)):
    key = body.phone
    if ratelimit.login_failures.blocked(key): raise HTTPException(429, "too many wrong PIN attempts; try again in 10 minutes")
    u = db.scalar(select(User).where(User.phone == body.phone))
    ok = verify_secret(body.pin, u.secret_hash if u else _DUMMY)
    if not u or not ok:
        ratelimit.login_failures.hit(key); raise HTTPException(401, "wrong phone number or PIN")
    ratelimit.login_failures.reset(key)
    return _session(u, db.get(Business, u.business_id))

class ProfilePatch(BaseModel):
    name: str | None = None
    preferred_language: str | None = None

@router.get("/business/profile")
def profile(u: User = Depends(current_user), db: Session = Depends(get_db)):
    b = db.get(Business, u.business_id); return {"id": b.id, "name": b.name, "language": b.preferred_language, "phoneLast4": u.phone[-4:]}

@router.patch("/business/profile")
def patch_profile(body: ProfilePatch, u: User = Depends(current_user), db: Session = Depends(get_db)):
    b = db.get(Business, u.business_id)
    if body.name is not None:
        n = " ".join(body.name.split())[:60]
        if not any(c.isalpha() for c in n): raise HTTPException(400, "business name is required")
        b.name = n
    if body.preferred_language is not None:
        if body.preferred_language not in LANGS: raise HTTPException(400, "unsupported language")
        b.preferred_language = body.preferred_language
    db.commit(); return {"id": b.id, "name": b.name, "language": b.preferred_language}
