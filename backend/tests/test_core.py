from datetime import date, timedelta
import pytest
from app import finance as F
from app.parser import parse

def say(client, sid, text, rid=None, **form):
    import uuid
    r = client.post(f"/api/v1/voice/sessions/{sid}/turn", data={"request_id": rid or uuid.uuid4().hex, "text_hint": text, **form}); assert r.status_code == 200, r.text; return r.json()
def new(client, lang="en"): return client.post("/api/v1/voice/sessions", params={"language": lang}).json()["session_id"]

def test_full_flow(client, db):
    sid = new(client)
    r = say(client, sid, "Ramesh bought groceries worth 800 rupees and paid 500")
    assert r["state"] == "awaiting_confirmation" and "300 rupees remaining" in r["assistant_text"]
    assert F.summary(db, 1, *F.period("day"))["sales_paise"] == 0            # nothing saved before confirmation
    r = say(client, sid, "yes"); assert r["committed_transaction_id"].startswith("sale:") and "300" in r["assistant_text"]
    assert say(client, sid, "yes")["committed_transaction_id"] is None       # repeated confirm is a no-op
    say(client, sid, "I spent 400 rupees buying vegetables"); say(client, sid, "yes")
    r = say(client, sid, "Ramesh paid the remaining 300 rupees"); assert "owes 300" in r["assistant_text"]; say(client, sid, "yes")
    r = say(client, sid, "How much business did I do today?")
    assert r["assistant_text"] == "Your total sales today are 800 rupees. You received 800 rupees and spent 400 rupees. Your recorded cash surplus is 400 rupees."

def test_multi_turn_clarification(client):
    sid = new(client)
    assert "How much were" in say(client, sid, "Sita bought groceries")["assistant_text"]
    assert "How much did Sita pay" in say(client, sid, "800")["assistant_text"]
    assert say(client, sid, "500")["state"] == "awaiting_confirmation"
    assert say(client, sid, "cancel")["state"] == "idle"

def test_idempotent_sale_and_validation(db):
    a = F.record_sale(db, 1, "k1", 10000, 0, "Dup"); b = F.record_sale(db, 1, "k1", 10000, 0, "Dup"); assert a.id == b.id
    with pytest.raises(F.FinanceError): F.record_sale(db, 1, "k2", -5, 0, "X")
    with pytest.raises(F.FinanceError): F.record_sale(db, 1, "k3", 100, 200, "X")
    with pytest.raises(F.FinanceError): F.record_sale(db, 1, "k4", 100, 0, None)
    c = F.find_customers(db, 1, "Dup")[0]
    with pytest.raises(F.Overpayment): F.record_payment(db, 1, "p1", c.id, 20000)
    F.record_payment(db, 1, "p2", c.id, 4000); assert F.outstanding(db, c.id) == 6000

def test_payment_not_counted_as_sale(db):
    F.record_sale(db, 1, "s", 5000, 0, "Dup"); before = F.summary(db, 1, *F.period("day"))["sales_paise"]
    F.record_payment(db, 1, "p", F.find_customers(db, 1, "Dup")[0].id, 1000)
    assert F.summary(db, 1, *F.period("day"))["sales_paise"] == before

def test_repeat_customers(db):
    y = date.today() - timedelta(days=30)
    F.record_sale(db, 1, "o1", 100, 100, "Latha", on=y)
    for i in range(3): F.record_sale(db, 1, f"n{i}", 100, 100, "Latha", on=date.today())
    F.record_sale(db, 1, "anon", 100, 100, None, on=date.today()); F.record_sale(db, 1, "first", 100, 100, "Newbie", on=date.today())
    assert F.repeat_customers(db, 1, date.today(), date.today()) == 1

def test_repeat_customer_first_and_return_inside_same_period(db):
    d1 = date(2026, 3, 2); d2 = date(2026, 3, 4)
    F.record_sale(db, 1, "a", 100, 100, "Mani", on=d1); F.record_sale(db, 1, "b", 100, 100, "Mani", on=d2); F.record_sale(db, 1, "c", 100, 100, "Once", on=d2)
    F.record_sale(db, 1, "d", 100, 100, "Same", on=d1); F.record_sale(db, 1, "e", 100, 100, "Same", on=d1)
    assert F.repeat_customers(db, 1, date(2026, 3, 1), date(2026, 3, 7)) == 1

def test_parser_mixed_language():
    for t in ["Ramesh bought groceries for 800 and paid 500", "Ramesh ne 800 rupaye ka samaan liya aur 500 pay kiya",
              "రమేష్ 800 రూపాయల సరుకులు తీసుకున్నాడు, 500 pay చేశాడు."]:
        p = parse(t); assert (p.intent, p.amount_paise, p.received_paise) == ("RECORD_SALE", 80000, 50000), t

def test_exact_money_parsing():
    from app.parser import numbers
    assert numbers("12.30 rupees") == [1230] and numbers("1,500") == [150000] and numbers("2 lakh") == [20000000] and numbers("०५००") == [50000]

def test_api_contract_shapes_and_control(client):
    sid = new(client)
    r = say(client, sid, "Meena bought rice worth 100 and paid 40")
    assert r["state"] == "awaiting_confirmation" and r["transaction_preview"]["amount"] == 100 and r["input_source"] == "text_hint" and r["understanding"] == "rules"
    r = client.post(f"/api/v1/voice/sessions/{sid}/turn", data={"request_id": "y", "control": "confirm"}).json(); assert r["committed_transaction_id"]
    d = client.get("/api/v1/dashboard").json(); assert d["outstandingCredit"] == 60 and any(x["customerName"] == "Meena" for x in d["transactions"])
    cust = [x for x in client.get("/api/v1/customers").json() if x["name"] == "Meena"][0]
    detail = client.get(f"/api/v1/customers/{cust['id']}").json(); assert cust["outstandingBalance"] == 60 and detail["transactions"]

def test_audio_without_credentials_is_honest(client):
    sid = new(client)
    r = client.post(f"/api/v1/voice/sessions/{sid}/turn", data={"request_id": "a"}, files={"audio": ("a.webm", b"123", "audio/webm")}).json()
    assert r["error"] == "stt_not_configured" and r["transcript"] is None and r["state"] == "error"

def test_empty_business_has_genuine_zeros(client):
    d = client.get("/api/v1/dashboard").json()
    assert d["todaySales"] == 0 and d["outstandingCredit"] == 0 and d["transactions"] == [] and d["customers"] == []

def test_acceptance_scenario(db):
    e = F.record_expense(db, 1, "e1", 50000, "vegetables"); s0 = F.summary(db, 1, *F.period("day"))
    assert (s0["expenses_paise"], s0["sales_paise"], s0["recorded_cash_surplus_paise"]) == (50000, 0, -50000)
    F.record_sale(db, 1, "s1", 80000, 50000, "Ramesh"); c = F.find_customers(db, 1, "Ramesh")[0]; assert F.outstanding(db, c.id) == 30000
    F.record_payment(db, 1, "p1", c.id, 20000); assert F.outstanding(db, c.id) == 10000
    F.edit_expense(db, 1, e.id, 40000); d = F.summary(db, 1, *F.period("day"))
    assert (d["sales_paise"], d["received_paise"], d["expenses_paise"], d["outstanding_paise"], d["recorded_cash_surplus_paise"]) == (80000, 70000, 40000, 10000, 30000)
    F.record_sale(db, 1, "s1", 80000, 50000, "Ramesh"); assert F.summary(db, 1, *F.period("day")) == d       # same key: no change
    with pytest.raises(F.Overpayment): F.record_payment(db, 1, "p2", c.id, 99999)
    assert F.summary(db, 1, *F.period("day")) == d
