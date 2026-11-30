from app import finance as F

def turn(client, sid, rid, **kw):
    files = kw.pop("files", None)
    r = client.post(f"/api/v1/voice/sessions/{sid}/turn", data={"request_id": rid, **kw}, files=files); assert r.status_code == 200, r.text; return r.json()
def new(client): return client.post("/api/v1/voice/sessions").json()["session_id"]
AUDIO = {"audio": ("rec.webm", b"fake-webm", "audio/webm;codecs=opus")}

def test_full_pipeline_audio_stt_groq_tts(client, mock_providers, db):
    mock_providers["stt"] = {"transcript": "Ramesh bought groceries worth 800 and paid 500", "language_code": "en-IN"}
    mock_providers["groq"] = {"intent": "RECORD_SALE", "customer_name": "Ramesh", "description": "groceries", "total_amount": 800, "received_amount": 500}
    sid = new(client)
    r = turn(client, sid, "a1", files=AUDIO, language="en")
    assert r["input_source"] == "stt" and r["understanding"] == "groq" and r["transcript"].startswith("Ramesh bought")
    assert r["state"] == "awaiting_confirmation" and r["speech_source"] == "sarvam" and r["audio_url"]
    assert client.get(r["audio_url"]).content == b"FAKEAUDIO"
    assert F.summary(db, 1, *F.period("day"))["sales_paise"] == 0
    r = turn(client, sid, "a2", control="confirm"); assert r["committed_transaction_id"].startswith("sale:") and "300 rupees remaining" in r["assistant_text"]
    d = client.get("/api/v1/dashboard").json(); assert d["todaySales"] == 800 and d["outstandingCredit"] == 300

def test_tts_failure_after_commit_keeps_transaction(client, mock_providers, db):
    sid = new(client); turn(client, sid, "1", text_hint="I spent 400 rupees on vegetables")
    mock_providers["tts"] = 500
    r = turn(client, sid, "2", control="confirm")
    assert r["committed_transaction_id"] and r["audio_url"] is None and r["tts_error"] == "server" and r["speech_source"] is None
    assert F.summary(db, 1, *F.period("day"))["expenses_paise"] == 40000
    mock_providers["tts"] = {"audios": ["QUJD"]}
    assert client.post("/api/v1/speech/synthesize", json={"text": r["assistant_text"], "language": "en"}).status_code == 200
    assert F.summary(db, 1, *F.period("day"))["expenses_paise"] == 40000       # replay never re-executes

def test_stt_failure_is_not_replaced_by_text_hint_and_retry_works(client, mock_providers):
    mock_providers["stt"] = {"transcript": ""}; sid = new(client)
    r = turn(client, sid, "same", files=AUDIO, text_hint="I spent 100 rupees on tea")
    assert r["error"] == "stt_empty" and r["transcript"] is None and r["state"] == "error" and "could not hear" in r["assistant_text"]
    assert client.get("/api/v1/transactions").json() == []
    mock_providers["stt"] = {"transcript": "I spent 100 rupees on tea"}
    r = turn(client, sid, "same", files=AUDIO)           # same request id retried after failure must run, not replay the error
    assert r["error"] is None and r["state"] == "awaiting_confirmation"

def test_unsupported_audio_type(client, mock_providers):
    r = turn(client, new(client), "u", files={"audio": ("x.txt", b"hello", "text/plain")}); assert r["error"] == "stt_bad_audio"

def test_provider_auth_failure_reported_without_secrets(client, mock_providers):
    mock_providers["stt"] = 401; r = turn(client, new(client), "x", files=AUDIO)
    assert r["error"] == "stt_auth" and "test-key" not in str(r)

def test_llm_down_falls_back_and_says_so(client, mock_providers):
    mock_providers["groq"] = 503
    r = turn(client, new(client), "x", text_hint="Ramesh bought groceries worth 800 and paid 500")
    assert r["understanding"] == "rules" and r["understanding_note"] == "server" and r["state"] == "awaiting_confirmation"

def test_hindi_session_gets_hindi_speech_request(client, mock_providers):
    sid = client.post("/api/v1/voice/sessions", params={"language": "hi"}).json()["session_id"]
    r = turn(client, sid, "h", text_hint="I spent 100 rupees on tea", language="hi")
    assert "रुपये" in r["assistant_text"] and mock_providers["bodies"][-1]["language_code"] == "hi-IN"

def test_persistence_survives_restart(client, db):
    F.record_sale(db, 1, "s", 80000, 50000, "Ramesh")
    from app import db as appdb
    appdb.engine.dispose(); appdb.init_db()                    # simulates a process restart against the same file
    with appdb.SessionLocal() as fresh: assert F.summary(fresh, 1, *F.period("day"))["outstanding_paise"] == 30000

def test_schema_upgrade_preserves_existing_rows(tmp_path):
    from sqlalchemy import create_engine, inspect, text
    from app import db as appdb
    eng = create_engine(f"sqlite:///{tmp_path}/old.db"); appdb.Base.metadata.create_all(eng)
    with eng.begin() as c:
        c.execute(text("INSERT INTO businesses(id,name,preferred_language,created_at) VALUES (1,'B','en','2026-01-01')"))
        c.execute(text("ALTER TABLE sales DROP COLUMN voided_at"))
    appdb._upgrade(eng); appdb._upgrade(eng)                    # idempotent
    assert "voided_at" in {c["name"] for c in inspect(eng).get_columns("sales")}
    with eng.connect() as c: assert c.execute(text("SELECT count(*) FROM businesses")).scalar() == 1

def test_reverse_endpoint_and_edit_endpoint(client, db):
    e = F.record_expense(db, 1, "e", 50000, "veg"); s = F.record_sale(db, 1, "s", 1000, 1000, None)
    assert client.patch(f"/api/v1/transactions/expense:{e.id}", json={"amount": 400}).status_code == 200
    assert client.get("/api/v1/dashboard").json()["todayExpenses"] == 400
    assert client.post(f"/api/v1/transactions/sale:{s.id}/reverse").status_code == 200
    assert client.post(f"/api/v1/transactions/sale:{s.id}/reverse").status_code == 404   # already reversed = gone
    assert client.patch("/api/v1/transactions/sale:1", json={"amount": 1}).status_code == 400

def test_no_secret_in_any_response(client, mock_providers):
    for path in ("/api/v1/ready", "/api/v1/health", "/api/v1/dashboard"):
        assert "test-key" not in client.get(path).text

def test_audio_expiry_returns_404(client):
    assert client.get("/api/v1/audio/doesnotexist").status_code == 404
