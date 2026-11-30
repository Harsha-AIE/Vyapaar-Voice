import pytest
from app import conversation as C, finance as F
from app.parser import Parsed

def test_reminder_uses_live_balance_and_never_claims_sent(client, db):
    F.record_sale(db, 1, "s", 80000, 50000, "Ramesh"); cid = int(client.get("/api/v1/customers").json()[0]["id"])
    r = client.post("/api/v1/reminders", json={"customer_id": cid}); assert r.status_code == 201
    j = r.json(); assert j["status"] == "prepared" and "Ramesh" in j["text"] and "300 rupees" in j["text"] and "Test Store" in j["text"] and j["amountDue"] == 300
    F.record_payment(db, 1, "p", cid, 30000)
    assert client.post("/api/v1/reminders", json={"customer_id": cid}).status_code == 409           # nothing outstanding any more
    s = client.post(f"/api/v1/reminders/{j['id']}/share-initiated", json={"channel": "whatsapp"}).json()
    assert s["status"] == "share_initiated" and s["channel"] == "whatsapp" and "not confirmed" in s["statusNote"]
    assert client.post(f"/api/v1/reminders/{j['id']}/share-initiated", json={"channel": "telegram"}).status_code == 400
    assert all(r["status"] in ("prepared", "share_initiated") for r in client.get("/api/v1/reminders").json())

def test_reminder_localized(client, db):
    F.record_sale(db, 1, "s", 10000, 0, "Latha")
    t = client.post("/api/v1/reminders", json={"customer_id": int(client.get("/api/v1/customers").json()[0]["id"]), "language": "hi"}).json()["text"]
    assert "100 रुपये" in t and "Latha" in t
    assert client.post("/api/v1/reminders", json={"customer_id": 9999}).status_code == 404

def test_voice_prepare_reminder_navigates_to_customer(db):
    F.record_sale(db, 1, "s", 80000, 0, "Ramesh"); r = C.handle(db, C.new_session(db, 1, "en").id, "", Parsed("PREPARE_REMINDER", customer="Ramesh"))
    assert "reminder for Ramesh" in r["assistant_text"] and r["ui_action"]["type"] == "navigate" and r["ui_action"]["to"].startswith("/customers/")
    assert "do not have a customer" in C.handle(db, C.new_session(db, 1, "en").id, "", Parsed("PREPARE_REMINDER", customer="Nobody"))["assistant_text"]
    F.record_sale(db, 1, "s2", 100, 100, "Paid")
    assert "nothing outstanding" in C.handle(db, C.new_session(db, 1, "en").id, "", Parsed("PREPARE_REMINDER", customer="Paid"))["assistant_text"]

def test_customer_create_patch_validation(client):
    r = client.post("/api/v1/customers", json={"name": "Ramesh", "phone": "98765 43210"}); assert r.status_code == 201 and r.json()["phone"] == "9876543210"
    assert client.post("/api/v1/customers", json={"name": "ramesh"}).status_code == 409
    assert client.post("/api/v1/customers", json={"name": "R2D2"}).status_code == 400 and client.post("/api/v1/customers", json={"name": "A", "phone": "12"}).status_code == 400
    cid = r.json()["id"]; assert client.patch(f"/api/v1/customers/{cid}", json={"phone": ""}).json()["phone"] is None
    assert client.patch(f"/api/v1/customers/{cid}", json={"name": "Ramesh Kumar"}).json()["name"] == "Ramesh Kumar"
    client.post("/api/v1/customers", json={"name": "Suresh"}); assert client.patch(f"/api/v1/customers/{cid}", json={"name": "suresh"}).status_code == 409

# ------------------------------------------------------------ onboarding (no account yet)
AUDIO = {"audio": ("a.webm", b"fake", "audio/webm")}

def test_onboarding_prompt_speaks_localized_text(anon, mock_providers):
    r = anon.post("/api/v1/onboarding/prompt", json={"step": "name", "language": "hi"}).json()
    assert "दुकान" in r["assistant_text"] and r["audio_url"] and mock_providers["bodies"][-1]["language_code"] == "hi-IN"
    assert anon.get(r["audio_url"]).status_code == 200                       # public onboarding audio, no token needed
    assert anon.post("/api/v1/onboarding/prompt", json={"step": "welcome", "language": "en", "name": "Lakshmi Stores"}).json()["assistant_text"] == "Welcome to VyaparVoice, Lakshmi Stores!"
    assert anon.post("/api/v1/onboarding/prompt", json={"step": "nope"}).status_code == 400 and anon.post("/api/v1/onboarding/prompt", json={"step": "welcome"}).status_code == 400

def test_onboarding_without_tts_still_returns_text(anon):
    r = anon.post("/api/v1/onboarding/prompt", json={"step": "language", "language": "en"}).json(); assert r["audio_url"] is None and r["tts_error"] == "not_configured" and r["assistant_text"]

@pytest.mark.parametrize("said,code", [("Telugu", "te"), ("తెలుగు", "te"), ("I want Tamil please", "ta"), ("हिंदी", "hi"), ("kannada", "kn"), ("English", "en")])
def test_onboarding_language_by_voice(anon, mock_providers, said, code):
    mock_providers["stt"] = {"transcript": said}
    r = anon.post("/api/v1/onboarding/listen", data={"step": "language", "language": "en"}, files=AUDIO).json(); assert r["error"] is None and r["language"] == code

def test_onboarding_language_not_understood(anon, mock_providers):
    mock_providers["stt"] = {"transcript": "banana bread"}; mock_providers["groq"] = {"intent": "UNKNOWN"}
    r = anon.post("/api/v1/onboarding/listen", data={"step": "language", "language": "en"}, files=AUDIO).json(); assert r["error"] == "language_not_understood" and r["language"] is None

def test_onboarding_business_name_with_and_without_llm(anon, mock_providers, monkeypatch):
    mock_providers["stt"] = {"transcript": "my shop is called Lakshmi Stores"}; mock_providers["groq"] = {"intent": "VOICE_ONBOARDING", "business_name": "Lakshmi Stores"}
    r = anon.post("/api/v1/onboarding/listen", data={"step": "name", "language": "en"}, files=AUDIO).json(); assert r["business_name"] == "Lakshmi Stores" and "Is that right" in r["assistant_text"]
    monkeypatch.delenv("GROQ_API_KEY")                                              # rule fallback strips the filler words
    r = anon.post("/api/v1/onboarding/listen", data={"step": "name", "language": "en"}, files=AUDIO).json(); assert r["business_name"] == "Lakshmi Stores"

def test_onboarding_stt_failures_are_reported_not_invented(anon, mock_providers):
    mock_providers["stt"] = {"transcript": ""}
    r = anon.post("/api/v1/onboarding/listen", data={"step": "name", "language": "en"}, files=AUDIO).json(); assert r["error"] == "stt_empty" and r["transcript"] is None
    r = anon.post("/api/v1/onboarding/listen", data={"step": "name", "language": "en"}, files={"audio": ("a.txt", b"x", "text/plain")}).json(); assert r["error"] == "stt_bad_audio"
    assert anon.post("/api/v1/onboarding/listen", data={"step": "bogus", "language": "en"}, files=AUDIO).status_code == 400

def test_onboarding_is_rate_limited(anon):
    codes = [anon.post("/api/v1/onboarding/prompt", json={"step": "name", "language": "en"}).status_code for _ in range(42)]
    assert codes.count(200) == 40 and codes[-1] == 429
