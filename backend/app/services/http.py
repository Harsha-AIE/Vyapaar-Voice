import httpx
from .errors import ProviderError, record_fail, record_ok

TRANSPORT: httpx.AsyncBaseTransport | None = None  # tests only

def _msg(r: httpx.Response) -> str:
    try:
        j = r.json()
        m = j.get("error", j) if isinstance(j, dict) else j
        m = m.get("message", m) if isinstance(m, dict) else m
        return str(m)[:200]
    except Exception:
        return r.text[:200]

async def send(provider: str, method: str, url: str, *, timeout: float, **kw) -> httpx.Response:
    try:
        async with httpx.AsyncClient(transport=TRANSPORT, timeout=timeout) as c:
            r = await c.request(method, url, **kw)
    except httpx.TimeoutException:
        record_fail(provider, "timeout"); raise ProviderError(provider, "timeout", "request timed out")
    except httpx.HTTPError:
        record_fail(provider, "unreachable"); raise ProviderError(provider, "unreachable", "could not reach provider")
    if r.status_code >= 400:
        kind = {401: "auth", 403: "auth", 429: "rate_limited", 400: "bad_request", 413: "bad_request", 422: "bad_request"}.get(r.status_code, "server")
        record_fail(provider, kind)
        raise ProviderError(provider, kind, _msg(r), r.status_code)
    record_ok(provider)
    return r
