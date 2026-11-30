"""Runs the whole pipeline (STT -> Groq -> state machine -> DB -> Sarvam TTS) against a THROWAWAY database,
never your real vyaparvoice.db.
Usage:  python scripts/test_voice_pipeline.py --audio sale.webm [--language en] [--confirm]
        python scripts/test_voice_pipeline.py --text "Ramesh bought groceries worth 800 and paid 500" --confirm
--text uses the development text_hint path (no STT call). --confirm then confirms and prints the dashboard."""
import argparse, mimetypes, os, pathlib, tempfile, uuid
import _common  # noqa: F401  (adds backend/ to sys.path, loads .env)
os.environ.setdefault("SECRET_KEY", "pipeline-test-only")
os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/pipeline_test.db"   # must be set before importing app
from fastapi.testclient import TestClient
from app.main import app

ap = argparse.ArgumentParser(); ap.add_argument("--audio"); ap.add_argument("--text"); ap.add_argument("--language", default="en"); ap.add_argument("--confirm", action="store_true")
a = ap.parse_args()
if bool(a.audio) == bool(a.text): raise SystemExit("give exactly one of --audio or --text")
with TestClient(app) as c:
    reg = c.post('/api/v1/auth/register', json={'phone': '9000000000', 'pin': '482915', 'business_name': 'Pipeline Test', 'language': a.language}).json()
    c.headers['Authorization'] = 'Bearer ' + reg['token']   # throwaway account in the throwaway DB
    sid = c.post("/api/v1/voice/sessions", params={"language": a.language}).json()["session_id"]
    def show(tag, r):
        print(f"--- {tag}\n  transcript   : {r['transcript']}\n  understanding: {r['understanding']} {r.get('understanding_note') or ''}\n  state/intent : {r['state']} / {r['intent']}\n  assistant    : {r['assistant_text']}\n  speech       : {r['speech_source']} {r['tts_error'] or ''}\n  error        : {r['error']}")
    if a.audio:
        p = pathlib.Path(a.audio); ct = {".webm": "audio/webm", ".m4a": "audio/mp4", ".ogg": "audio/ogg"}.get(p.suffix.lower()) or mimetypes.guess_type(p.name)[0] or "audio/wav"
        r = c.post(f"/api/v1/voice/sessions/{sid}/turn", data={"request_id": uuid.uuid4().hex, "language": a.language}, files={"audio": (p.name, p.read_bytes(), ct)}).json()
    else:
        r = c.post(f"/api/v1/voice/sessions/{sid}/turn", data={"request_id": uuid.uuid4().hex, "language": a.language, "text_hint": a.text}).json()
    show("turn 1", r)
    if r.get("audio_url"):
        out = pathlib.Path("pipeline_reply.mp3"); out.write_bytes(c.get(r["audio_url"]).content); print(f"  reply audio  : saved {out}")
    if a.confirm and r["requires_confirmation"]:
        r2 = c.post(f"/api/v1/voice/sessions/{sid}/turn", data={"request_id": uuid.uuid4().hex, "language": a.language, "control": "confirm"}).json()
        show("confirm", r2); d = c.get("/api/v1/dashboard").json()
        print(f"  dashboard    : sales={d['todaySales']} received={d['todayMoneyReceived']} expenses={d['todayExpenses']} outstanding={d['outstandingCredit']}")
    raise SystemExit(0 if r["error"] is None else 1)
