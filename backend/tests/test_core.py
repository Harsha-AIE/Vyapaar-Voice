import os, tempfile
os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/t.db"
import pytest
from datetime import date, timedelta
from fastapi.testclient import TestClient
from app import finance as F
from app.db import SessionLocal, init_db
from app.main import app
from app.parser import parse

init_db()
c = TestClient(app)

def say(sid, text, rid="r"):
    r = c.post(f"/api/v1/voice/sessions/{sid}/turn", data={"request_id": rid, "text_hint": text}); assert r.status_code == 200, r.text; return r.json()

def test_full_flow():
    sid = c.post("/api/v1/voice/sessions").json()["session_id"]
    r = say(sid, "Ramesh bought groceries worth 800 rupees and paid 500")
    assert r["state"] == "awaiting_confirmation" and "300 rupees remaining" in r["assistant_text"]
    with SessionLocal() as db: assert F.summary(db, 1, *F.period("day"))["sales_paise"] == 0   # nothing saved before confirm
    r = say(sid, "yes"); assert r["committed_transaction_id"].startswith("sale:") and "300" in r["assistant_text"]
    r = say(sid, "yes"); assert r["committed_transaction_id"] is None                      # repeat confirm is a no-op
    say(sid, "I spent 400 rupees buying vegetables"); say(sid, "yes")
    r = say(sid, "Ramesh paid the remaining 300 rupees"); assert "owes 300" in r["assistant_text"]; say(sid, "yes")
    r = say(sid, "How much business did I do today?")
    assert r["assistant_text"].startswith("Your total sales are 800 rupees. You received 800 rupees and spent 400 rupees. Your recorded cash surplus is 400")

def test_multi_turn_clarification():
    sid = c.post("/api/v1/voice/sessions").json()["session_id"]
    assert "How much were" in say(sid, "Sita bought groceries")["assistant_text"]
    assert "How much did Sita pay" in say(sid, "800")["assistant_text"]
    assert say(sid, "500")["state"] == "awaiting_confirmation"
    assert say(sid, "cancel")["state"] == "idle"

def test_idempotent_sale_and_validation():
    with SessionLocal() as db:
        a = F.record_sale(db, 1, "k1", 10000, 0, "Dup"); b = F.record_sale(db, 1, "k1", 10000, 0, "Dup")
        assert a.id == b.id
        with pytest.raises(F.FinanceError): F.record_sale(db, 1, "k2", -5, 0, "X")
        with pytest.raises(F.FinanceError): F.record_sale(db, 1, "k3", 100, 200, "X")
        with pytest.raises(F.FinanceError): F.record_sale(db, 1, "k4", 100, 0, None)       # anonymous credit
        cust = F.find_customers(db, 1, "Dup")[0]
        with pytest.raises(F.Overpayment): F.record_payment(db, 1, "p1", cust.id, 20000)
        F.record_payment(db, 1, "p2", cust.id, 4000); assert F.outstanding(db, cust.id) == 6000

def test_payment_not_counted_as_sale():
    with SessionLocal() as db:
        before = F.summary(db, 1, *F.period("day"))["sales_paise"]
        cust = F.find_customers(db, 1, "Dup")[0]; F.record_payment(db, 1, "p3", cust.id, 1000)
        assert F.summary(db, 1, *F.period("day"))["sales_paise"] == before

def test_repeat_customers_unique_and_anonymous():
    with SessionLocal() as db:
        y = date.today() - timedelta(days=30)
        F.record_sale(db, 1, "o1", 100, 100, "Latha", on=y)
        for i in range(3): F.record_sale(db, 1, f"n{i}", 100, 100, "Latha", on=date.today())   # 3 visits, still 1 customer
        F.record_sale(db, 1, "anon", 100, 100, None, on=date.today())
        F.record_sale(db, 1, "first", 100, 100, "Newbie", on=date.today())
        assert F.repeat_customers(db, 1, date.today(), date.today()) == 1

def test_parser_mixed_language():
    for t in ["Ramesh bought groceries for 800 and paid 500", "Ramesh ne 800 rupaye ka samaan liya aur 500 pay kiya",
              "రమేష్ 800 రూపాయల సరుకులు తీసుకున్నాడు, 500 pay చేశాడు."]:
        p = parse(t); assert (p.intent, p.amount_paise, p.received_paise) == ("RECORD_SALE", 80000, 50000), t

def test_api_contract_shapes_and_control():
    sid = c.post("/api/v1/voice/sessions").json()["session_id"]
    r = c.post(f"/api/v1/voice/sessions/{sid}/turn", data={"request_id": "x", "text_hint": "Meena bought rice worth 100 and paid 40"}).json()
    assert r["state"] == "awaiting_confirmation" and r["transaction_preview"]["amount"] == 100
    r = c.post(f"/api/v1/voice/sessions/{sid}/turn", data={"request_id": "y", "control": "confirm"}).json()
    assert r["committed_transaction_id"]
    d = c.get("/api/v1/dashboard").json()
    assert d["outstandingCredit"] > 0 and any(x["customerName"] == "Meena" for x in d["transactions"])
    cust = [x for x in c.get("/api/v1/customers").json() if x["name"] == "Meena"][0]
    assert cust["outstandingBalance"] == 60 and c.get(f"/api/v1/customers/{cust['id']}").json()["transactions"]

def test_audio_without_stt_is_honest():
    sid = c.post("/api/v1/voice/sessions").json()["session_id"]
    r = c.post(f"/api/v1/voice/sessions/{sid}/turn", data={"request_id": "a"}, files={"audio": ("a.webm", b"123", "audio/webm")}).json()
    assert r["error"] == "stt_not_configured" and r["transcript"] is None
