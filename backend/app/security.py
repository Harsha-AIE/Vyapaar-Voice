"""Password/PIN hashing (scrypt) and signed expiring tokens (HMAC-SHA256), stdlib only."""
import base64, hashlib, hmac, json, os, secrets, time
from pathlib import Path
from .config import BACKEND_DIR

TOKEN_TTL = 7 * 24 * 3600

def _key() -> bytes:
    k = os.environ.get("SECRET_KEY", "")
    if k: return k.encode()
    if os.environ.get("APP_ENV", "development") == "production":
        raise RuntimeError("SECRET_KEY must be set when APP_ENV=production")
    f = Path(os.environ.get("SECRET_KEY_FILE", str(Path(BACKEND_DIR) / ".secret_key")))          # dev convenience: generated once, git-ignored
    if not f.exists():
        f.write_text(secrets.token_hex(32)); 
        try: f.chmod(0o600)
        except OSError: pass
    return f.read_text().strip().encode()

def hash_secret(s: str) -> str:
    salt = os.urandom(16)
    return f"scrypt${salt.hex()}${hashlib.scrypt(s.encode(), salt=salt, n=2 ** 14, r=8, p=1, dklen=32).hex()}"

def verify_secret(s: str, stored: str) -> bool:
    try:
        _, salt, h = stored.split("$")
        got = hashlib.scrypt(s.encode(), salt=bytes.fromhex(salt), n=2 ** 14, r=8, p=1, dklen=32)
        return hmac.compare_digest(got, bytes.fromhex(h))
    except (ValueError, TypeError):
        return False

def _b64(b: bytes) -> str: return base64.urlsafe_b64encode(b).rstrip(b"=").decode()
def _unb64(s: str) -> bytes: return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))

def make_token(user_id: int, business_id: int, ttl: int = TOKEN_TTL) -> str:
    p = _b64(json.dumps({"u": user_id, "b": business_id, "exp": int(time.time()) + ttl}).encode())
    return f"{p}.{_b64(hmac.new(_key(), p.encode(), hashlib.sha256).digest())}"

def read_token(token: str) -> dict | None:
    try:
        p, sig = token.split(".")
        if not hmac.compare_digest(_unb64(sig), hmac.new(_key(), p.encode(), hashlib.sha256).digest()): return None
        d = json.loads(_unb64(p))
        return d if d["exp"] >= time.time() else None
    except (ValueError, KeyError, TypeError):
        return None
