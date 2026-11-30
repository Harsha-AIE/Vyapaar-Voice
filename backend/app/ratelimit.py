import time
from collections import defaultdict, deque

class Limiter:
    """In-memory sliding window (single process). Production would use a shared store."""
    def __init__(self, limit: int, window: float): self.limit, self.window, self.hits = limit, window, defaultdict(deque)
    def _prune(self, key):
        q = self.hits[key]
        while q and q[0] < time.time() - self.window: q.popleft()
        return q
    def blocked(self, key: str) -> bool: return len(self._prune(key)) >= self.limit
    def hit(self, key: str) -> None: self._prune(key).append(time.time())
    def reset(self, key: str | None = None):
        self.hits.clear() if key is None else self.hits.pop(key, None)

login_failures = Limiter(5, 600)      # 5 wrong PINs / 10 min per phone
register_hits = Limiter(10, 3600)     # per IP
onboarding_hits = Limiter(40, 600)    # unauthenticated voice onboarding calls per IP
