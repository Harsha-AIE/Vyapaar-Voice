import time

class ProviderError(Exception):
    """kind: not_configured | auth | rate_limited | timeout | unreachable | bad_request | bad_audio | empty | invalid_output | server"""
    def __init__(self, provider: str, kind: str, message: str = "", status: int | None = None):
        super().__init__(f"{provider}:{kind}: {message}")
        self.provider, self.kind, self.message, self.status = provider, kind, message, status

# Live status per provider, updated only by real calls (never by merely having env vars).
HEALTH: dict[str, dict] = {}

def record_ok(provider: str) -> None:
    HEALTH[provider] = {"status": "verified", "at": time.time()}

def record_fail(provider: str, kind: str) -> None:
    status = {"auth": "auth_failed", "unreachable": "unreachable", "timeout": "unreachable",
              "rate_limited": "unavailable", "server": "unavailable"}.get(kind)
    if status:  # request-shaped failures (bad audio, empty speech) say nothing about the provider
        HEALTH[provider] = {"status": status, "at": time.time()}
