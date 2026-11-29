"""In-memory, short-lived store for generated speech. Nothing is written to disk."""
import time, uuid
_TTL, _MAX = 600, 50
_items: dict[str, tuple[bytes, str, float]] = {}

def put(audio: bytes, mime: str) -> str:
    now = time.time()
    for k in [k for k, v in _items.items() if v[2] < now]:
        del _items[k]
    while len(_items) >= _MAX:
        del _items[min(_items, key=lambda k: _items[k][2])]
    aid = uuid.uuid4().hex
    _items[aid] = (audio, mime, now + _TTL)
    return aid

def get(aid: str) -> tuple[bytes, str] | None:
    v = _items.get(aid)
    return (v[0], v[1]) if v and v[2] >= time.time() else None
