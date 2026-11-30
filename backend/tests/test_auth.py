import pytest
from fastapi.testclient import TestClient
from app import finance as F, security
from app.main import app
from conftest import register

PROTECTED = [("get", "/api/v1/dashboard"), ("get", "/api/v1/transactions"), ("get", "/api/v1/customers"), ("get", "/api/v1/products"), ("get", "/api/v1/reminders"),
             ("get", "/api/v1/business/profile"), ("post", "/api/v1/voice/sessions"), ("get", "/api/v1/reports/summary"), ("get", "/api/v1/inventory/summary")]

@pytest.mark.parametrize("method,path", PROTECTED)
def test_protected_endpoints_require_auth(anon, method, path):
    assert getattr(anon, method)(path).status_code == 401

def test_public_endpoints_leak_nothing(anon):
    assert anon.get("/api/v1/health").status_code == 200
    assert "key" not in anon.get("/api/v1/ready").text.lower().replace("not_configured", "")

@pytest.mark.parametrize("phone,pin", [("12345", "482915"), ("9876543210", "123456"), ("9876543210", "111111"), ("9876543210", "48291"), ("9876543210", "abcdef")])
def test_registration_validation(anon, phone, pin):
    assert anon.post("/api/v1/auth/register", json={"phone": phone, "pin": pin, "business_name": "X Shop", "language": "en"}).status_code == 422

def test_register_rejects_bad_name_language_and_duplicate_phone(anon):
    assert anon.post("/api/v1/auth/register", json={"phone": "9876543210", "pin": "482915", "business_name": "1234", "language": "en"}).status_code == 422
    assert anon.post("/api/v1/auth/register", json={"phone": "9876543210", "pin": "482915", "business_name": "Shop", "language": "xx"}).status_code == 422
    register(anon); r = anon.post("/api/v1/auth/register", json={"phone": "98765 43210", "pin": "739204", "business_name": "Other", "language": "en"})
    assert r.status_code == 409

def test_pin_is_hashed_and_login_works(anon, db):
    register(anon); from app.db import User; from sqlalchemy import select
    u = db.scalar(select(User)); assert u.secret_hash.startswith("scrypt$") and "482915" not in u.secret_hash
    r = anon.post("/api/v1/auth/login", json={"phone": "+91 9876543210"[3:], "pin": "482915"}); assert r.status_code == 200 and r.json()["business"]["name"] == "Test Store"

def test_wrong_pin_and_lockout(anon):
    register(anon)
    for _ in range(5): assert anon.post("/api/v1/auth/login", json={"phone": "9876543210", "pin": "000001"}).status_code == 401
    assert anon.post("/api/v1/auth/login", json={"phone": "9876543210", "pin": "482915"}).status_code == 429   # even the right PIN is blocked

def test_unknown_phone_looks_like_wrong_pin(anon):
    r = anon.post("/api/v1/auth/login", json={"phone": "9000000000", "pin": "482915"}); assert r.status_code == 401 and r.json()["detail"] == "wrong phone number or PIN"

def test_tampered_expired_and_garbage_tokens_rejected(anon):
    tok = register(anon)["token"]
    for bad in [tok[:-3] + "abc", tok + "x", "garbage", "", security.make_token(1, 1, ttl=-5), tok.split(".")[0] + ".AAAA"]:
        assert anon.get("/api/v1/dashboard", headers={"Authorization": "Bearer " + bad}).status_code == 401
    assert anon.get("/api/v1/dashboard", headers={"Authorization": "Basic " + tok}).status_code == 401
    assert anon.get("/api/v1/dashboard", headers={"Authorization": "Bearer " + tok}).status_code == 200

def test_first_account_adopts_existing_business_data(anon, db):
    F.record_sale(db, 1, "legacy", 50000, 20000, "Ramesh")          # data created before accounts existed
    register(anon, name="My Kirana")
    anon.headers["Authorization"] = "Bearer " + anon.post("/api/v1/auth/login", json={"phone": "9876543210", "pin": "482915"}).json()["token"]
    d = anon.get("/api/v1/dashboard").json(); assert d["todaySales"] == 500 and d["outstandingCredit"] == 300
    assert anon.get("/api/v1/business/profile").json()["name"] == "My Kirana"

def test_second_business_starts_empty_and_is_isolated(client, client_b, db):
    F.record_sale(db, 1, "s", 80000, 50000, "Ramesh"); F.record_expense(db, 1, "e", 40000, "veg")
    cid = client.get("/api/v1/customers").json()[0]["id"]; eid = [t for t in client.get("/api/v1/transactions").json() if t["type"] == "expense"][0]["id"]
    assert client_b.get("/api/v1/dashboard").json()["todaySales"] == 0 and client_b.get("/api/v1/customers").json() == [] and client_b.get("/api/v1/transactions").json() == []
    assert client_b.get(f"/api/v1/customers/{cid}").status_code == 404
    assert client_b.patch(f"/api/v1/customers/{cid}", json={"name": "Hacked"}).status_code == 404
    assert client_b.post(f"/api/v1/transactions/{eid}/reverse").status_code == 404
    assert client_b.patch(f"/api/v1/transactions/{eid}", json={"amount": 1}).status_code in (400, 404)
    assert client.get("/api/v1/dashboard").json()["todayExpenses"] == 400        # A untouched

def test_voice_sessions_audio_and_reminders_are_isolated(client, client_b, mock_providers, db):
    F.record_sale(db, 1, "s", 80000, 0, "Ramesh")
    sid = client.post("/api/v1/voice/sessions").json()["session_id"]
    assert client_b.get(f"/api/v1/voice/sessions/{sid}").status_code == 404
    assert client_b.post(f"/api/v1/voice/sessions/{sid}/turn", data={"request_id": "x", "text_hint": "I spent 5 rupees on tea"}).status_code == 404
    assert client_b.post(f"/api/v1/voice/sessions/{sid}/cancel").status_code == 404
    r = client.post(f"/api/v1/voice/sessions/{sid}/turn", data={"request_id": "1", "text_hint": "I spent 5 rupees on tea"}).json(); url = r["audio_url"]
    assert client.get(url).status_code == 200 and client_b.get(url).status_code == 404 and TestClient(app).get(url).status_code == 404
    cid = int(client.get("/api/v1/customers").json()[0]["id"])
    assert client_b.post("/api/v1/reminders", json={"customer_id": cid}).status_code == 404
    rid = client.post("/api/v1/reminders", json={"customer_id": cid}).json()["id"]
    assert client_b.post(f"/api/v1/reminders/{rid}/share-initiated", json={"channel": "sms"}).status_code == 404 and client_b.get("/api/v1/reminders").json() == []

def test_business_id_in_body_is_ignored(client_b, client):
    r = client_b.post("/api/v1/customers", json={"name": "Mallory", "phone": "9000000001", "business_id": 1}); assert r.status_code == 201
    assert [c["name"] for c in client.get("/api/v1/customers").json()] == []

def test_profile_get_patch(client):
    assert client.get("/api/v1/business/profile").json()["phoneLast4"] == "3210"
    assert client.patch("/api/v1/business/profile", json={"name": "New Name", "preferred_language": "te"}).json()["language"] == "te"
    assert client.patch("/api/v1/business/profile", json={"preferred_language": "xx"}).status_code == 400
    assert client.patch("/api/v1/business/profile", json={"name": "123"}).status_code == 400

def test_secret_key_required_in_production(monkeypatch):
    monkeypatch.delenv("SECRET_KEY"); monkeypatch.setenv("APP_ENV", "production")
    with pytest.raises(RuntimeError): security.make_token(1, 1)
