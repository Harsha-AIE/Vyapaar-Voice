from fastapi import Depends, Header, HTTPException
from sqlalchemy.orm import Session
from .db import SessionLocal, User
from .security import read_token

def get_db():
    with SessionLocal() as db: yield db

def _resolve(authorization: str | None, db: Session) -> User | None:
    if not authorization or not authorization.lower().startswith("bearer "): return None
    d = read_token(authorization[7:].strip())
    u = db.get(User, d["u"]) if d else None
    return u if u and u.business_id == d["b"] else None

def current_user(authorization: str | None = Header(None), db: Session = Depends(get_db)) -> User:
    """The business id always comes from the verified token, never from the request body or URL."""
    u = _resolve(authorization, db)
    if not u: raise HTTPException(401, "authentication required", headers={"WWW-Authenticate": "Bearer"})
    return u

def optional_user(authorization: str | None = Header(None), db: Session = Depends(get_db)) -> User | None:
    return _resolve(authorization, db)
