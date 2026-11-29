import base64, json, os, tempfile
os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/test.db"
import httpx, pytest
from fastapi.testclient import TestClient
from app import db as appdb
from app.main import app
from app.services import audio_store, http as svc_http
from app.services.errors import HEALTH

PROVIDER_VARS = ["SARVAM_API_KEY", "GROQ_API_KEY", "GROQ_MODEL", "SARVAM_TTS_SPEAKER", "SARVAM_TTS_SPEAKER_HI"]

@pytest.fixture(autouse=True)
def fresh(monkeypatch):
    """Every test gets an empty database and no provider credentials unless it opts in."""
    appdb.Base.metadata.drop_all(appdb.engine)
    appdb.init_db()
    for v in PROVIDER_VARS: monkeypatch.delenv(v, raising=False)
    HEALTH.clear(); audio_store._items.clear(); svc_http.TRANSPORT = None
    yield
    svc_http.TRANSPORT = None

@pytest.fixture
def client(): return TestClient(app)

@pytest.fixture
def db():
    with appdb.SessionLocal() as s: yield s

@pytest.fixture
def mock_providers(monkeypatch):
    """Test-only fake Sarvam/Groq servers behind httpx.MockTransport. Each value may be a dict (200 body) or an int status."""
    monkeypatch.setenv("SARVAM_API_KEY", "test-key"); monkeypatch.setenv("GROQ_API_KEY", "test-key"); monkeypatch.setenv("GROQ_MODEL", "test-model")
    st = {"stt": {"transcript": "hello", "language_code": "en-IN"}, "tts": {"audios": [base64.b64encode(b"FAKEAUDIO").decode()]},
          "groq": {"intent": "UNKNOWN"}, "groq_raw": None, "calls": [], "bodies": []}
    def reply(v, wrap=None):
        if isinstance(v, int): return httpx.Response(v, json={"error": {"message": "boom"}})
        return httpx.Response(200, json=wrap(v) if wrap else v)
    def handler(req: httpx.Request):
        st["calls"].append(req.url.path)
        if req.url.path == "/speech-to-text": return reply(st["stt"])
        if req.url.path == "/text-to-speech":
            st["bodies"].append(json.loads(req.content)); return reply(st["tts"])
        if req.url.path.endswith("/chat/completions"):
            raw = st["groq_raw"] if st["groq_raw"] is not None else json.dumps(st["groq"]) if not isinstance(st["groq"], int) else None
            if raw is None: return reply(st["groq"])
            return httpx.Response(200, json={"choices": [{"message": {"content": raw}}]})
        if req.url.path.endswith("/models"): return httpx.Response(200, json={"data": [{"id": "test-model"}]})
        return httpx.Response(404)
    svc_http.TRANSPORT = httpx.MockTransport(handler)
    return st
