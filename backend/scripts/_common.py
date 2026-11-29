"""Shared helper: makes `app` importable when running `python scripts/<name>.py` from the backend folder."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from app.config import get_settings  # noqa: E402  (also loads backend/.env and ../.env)

def fail(msg: str, code: int = 1):
    print(f"FAIL: {msg}"); raise SystemExit(code)
