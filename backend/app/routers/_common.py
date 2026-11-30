from fastapi import HTTPException
from app.errors import FinanceError, StockError
from app.services.errors import ProviderError

def http_status(e: ProviderError) -> int:
    return {"not_configured": 503, "auth": 502, "rate_limited": 429, "timeout": 504, "unreachable": 502, "bad_audio": 400, "bad_request": 400, "empty": 422}.get(e.kind, 502)

STT_CODE = {"empty": "stt_empty", "not_configured": "stt_not_configured", "bad_audio": "stt_bad_audio", "auth": "stt_auth", "rate_limited": "stt_rate_limited",
            "timeout": "stt_timeout", "unreachable": "stt_unreachable"}

def fin_http(e: FinanceError) -> HTTPException:
    m = str(e)
    if isinstance(e, StockError) or "already exists" in m: return HTTPException(409, m)
    return HTTPException(404 if "not found" in m else 400, m)
