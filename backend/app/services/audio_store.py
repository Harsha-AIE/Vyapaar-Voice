"""In-memory, short-lived store for generated speech. Nothing is written to disk."""
import time, uuid
_TTL, _MAX = 600, 50
_items: dict[str, tuple[bytes, str, float, int | None]] = {}

def put(audio: bytes, mime: str, owner: int | None = None) -> str:
    now = time.time()
    for k in [k for k, v in _items.items() if v[2] < now]:
        del _items[k]
    while len(_items) >= _MAX:
        del _items[min(_items, key=lambda k: _items[k][2])]
    aid = uuid.uuid4().hex
    _items[aid] = (audio, mime, now + _TTL, owner)
    return aid

def get(aid: str, viewer: int | None = None) -> tuple[bytes, str] | None:
    """owner None = public (onboarding prompts); otherwise only the owning business may fetch it."""
    v = _items.get(aid)
    if not v or v[2] < time.time(): return None
    if v[3] is not None and v[3] != viewer: return None
    return v[0], v[1]
