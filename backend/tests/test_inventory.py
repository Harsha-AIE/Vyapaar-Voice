import uuid
import pytest
from app import conversation as C, finance as F, inventory as INV
from app.parser import Parsed, parse
from app.units import fmt, to_milli

def rid(): return uuid.uuid4().hex
def mk(client, name="Rice", unit="kg", opening=None, low=None):
    r = client.post("/api/v1/products", json={"name": name, "unit": unit, "opening_quantity": opening, "low_stock_threshold": low, "request_id": rid()}); assert r.status_code == 201, r.text; return r.json()
def move(client, pid, kind, qty, **kw):
    return client.post("/api/v1/inventory/movements", json={"product_id": pid, "kind": kind, "quantity": qty, "request_id": kw.pop("request_id", rid()), **kw})

def test_unit_conversion_is_exact():
    assert to_milli("20", "kilos") == (20000, "kg") and to_milli("500", "g") == (500, "kg") and to_milli("1.5", "litre") == (1500, "l") and to_milli(2, "dozen") == (24000, "piece")
    for bad in [(0, "kg"), (-1, "kg"), ("0.0001", "kg"), (5, "bogus"), (10 ** 7, "kg")]: assert to_milli(*bad) is None
    assert fmt(20000, "kg") == "20 kg" and fmt(500, "kg") == "0.5 kg" and fmt(1250, "l") == "1.25 l"

def test_create_list_threshold_and_low_flag(client):
    p = mk(client, opening=10, low=5); assert p["level"] == 10 and p["unit"] == "kg" and p["isLow"] is False and p["lowStockThreshold"] == 5
    assert client.post("/api/v1/products", json={"name": "rice", "unit": "kg"}).status_code == 409           # duplicate (case-insensitive)
    assert client.post("/api/v1/products", json={"name": "Salt", "unit": "bogus"}).status_code == 400
    assert client.post("/api/v1/products", json={"name": "Salt", "unit": "kg", "opening_quantity": "-1"}).status_code == 400
    move(client, p["id"], "adjustment", -6, note="spoilage"); assert client.get("/api/v1/inventory/low-stock").json()[0]["name"] == "Rice"
    assert client.get("/api/v1/inventory/summary").json()["lowStockCount"] == 1 and client.get("/api/v1/dashboard").json()["lowStock"][0]["level"] == 4
    assert client.patch(f"/api/v1/products/{p['id']}", json={"low_stock_threshold": None}).json()["lowStockThreshold"] is None

def test_purchase_books_one_expense_and_updates_stock(client):
    p = mk(client); r = move(client, p["id"], "purchase", 20, unit="kilos", cost=800); assert r.status_code == 201 and r.json()["product"]["level"] == 20
    d = client.get("/api/v1/dashboard").json(); assert d["todayExpenses"] == 800 and d["recordedCashSurplus"] == -800       # counted once
    assert sum(1 for t in client.get("/api/v1/transactions").json() if t["type"] == "expense") == 1
    assert [m["kind"] for m in client.get(f"/api/v1/products/{p['id']}/movements").json()] == ["purchase"]

def test_purchase_is_idempotent_and_validated(client):
    p = mk(client); k = rid()
    assert move(client, p["id"], "purchase", 5, cost=100, request_id=k).status_code == 201 and move(client, p["id"], "purchase", 5, cost=100, request_id=k).status_code == 201
    assert client.get(f"/api/v1/products/{p['id']}").json()["level"] == 5 and client.get("/api/v1/dashboard").json()["todayExpenses"] == 100
    assert move(client, p["id"], "purchase", 5).status_code == 400                       # cost required
    assert move(client, p["id"], "purchase", 5, cost=-1).status_code == 400
    assert move(client, p["id"], "purchase", -5, cost=10).status_code == 400
    assert move(client, p["id"], "bogus", 5).status_code == 400

def test_units_converted_and_mismatch_rejected(client):
    p = mk(client); move(client, p["id"], "purchase", 500, unit="g", cost=50); assert client.get(f"/api/v1/products/{p['id']}").json()["level"] == 0.5
    assert move(client, p["id"], "purchase", 1, unit="litre", cost=10).status_code == 409
    assert move(client, p["id"], "adjustment", 0.0001).status_code == 400

def test_adjustment_cannot_go_negative(client):
    p = mk(client, opening=2); assert move(client, p["id"], "adjustment", -3).status_code == 409 and client.get(f"/api/v1/products/{p['id']}").json()["level"] == 2

def test_sale_items_deduct_stock_atomically(client, db):
    p = mk(client, opening=10)
    F.record_sale(db, 1, "s1", 10000, 10000, None, "rice", items=[{"name": "rice", "qty_milli": 2000, "unit": "kg"}])
    assert client.get(f"/api/v1/products/{p['id']}").json()["level"] == 8
    with pytest.raises(F.StockError): F.record_sale(db, 1, "s2", 10000, 10000, None, "rice", items=[{"name": "Rice", "qty_milli": 9000, "unit": "kg"}])
    assert client.get(f"/api/v1/products/{p['id']}").json()["level"] == 8 and client.get("/api/v1/dashboard").json()["todaySales"] == 100     # failed sale left no trace
    with pytest.raises(F.StockError): F.record_sale(db, 1, "s3", 100, 100, None, "x", items=[{"name": "rice", "qty_milli": 1, "unit": "l"}])
    with pytest.raises(F.StockError): F.record_sale(db, 1, "s4", 500, 500, None, "x", items=[{"name": "unknown thing", "qty_milli": 1000, "unit": "kg"}])      # untracked product: block sale
    assert client.get(f"/api/v1/products/{p['id']}").json()["level"] == 8

def test_reversing_sale_restores_stock_and_purchase_is_protected(client, db):
    p = mk(client); move(client, p["id"], "purchase", 10, cost=500)
    s = F.record_sale(db, 1, "s", 5000, 5000, None, "rice", items=[{"name": "rice", "qty_milli": 4000, "unit": "kg"}])
    eid = [t["id"] for t in client.get("/api/v1/transactions").json() if t["type"] == "expense"][0]
    assert client.post(f"/api/v1/transactions/{eid}/reverse").status_code == 409                 # 4 kg already sold: stock would go negative
    assert client.post(f"/api/v1/transactions/sale:{s.id}/reverse").status_code == 200 and client.get(f"/api/v1/products/{p['id']}").json()["level"] == 10
    assert client.post(f"/api/v1/transactions/{eid}/reverse").status_code == 200 and client.get(f"/api/v1/products/{p['id']}").json()["level"] == 0
    assert client.get("/api/v1/dashboard").json()["todayExpenses"] == 0

def test_editing_stock_purchase_cost_syncs(client):
    p = mk(client); move(client, p["id"], "purchase", 10, cost=500)
    eid = [t["id"] for t in client.get("/api/v1/transactions").json() if t["type"] == "expense"][0]
    assert client.patch(f"/api/v1/transactions/{eid}", json={"amount": 400}).status_code == 200
    assert client.get(f"/api/v1/products/{p['id']}/movements").json()[0]["totalCost"] == 400

def test_inventory_is_isolated_between_businesses(client, client_b):
    p = mk(client, opening=5); assert client_b.get("/api/v1/products").json() == []
    assert client_b.get(f"/api/v1/products/{p['id']}").status_code == 404 and client_b.get(f"/api/v1/products/{p['id']}/movements").status_code == 404
    assert move(client_b, p["id"], "adjustment", 1).status_code == 404 and client_b.patch(f"/api/v1/products/{p['id']}", json={"name": "x"}).status_code == 404
    assert mk(client_b, "Rice")["level"] == 0                                                  # same name is fine in another business

# ---------------------------------------------------------------- voice
def session(db, lang="en"): return C.new_session(db, 1, lang).id
def h(db, sid, text="", parsed=None, **kw): return C.handle(db, sid, text, parsed, **kw)

def test_voice_stock_purchase_multi_turn_creates_product(db):
    sid = session(db)
    r = h(db, sid, "", Parsed("STOCK_PURCHASE", product="rice")); assert "How much did you buy" in r["assistant_text"]
    assert "did not catch" in h(db, sid, "some")["assistant_text"]
    r = h(db, sid, "20 kilos"); assert "How much did you pay" in r["assistant_text"]
    r = h(db, sid, "800"); assert r["requires_confirmation"] and "rice is new" in r["assistant_text"] and "20 kg" in r["assistant_text"] and "800 rupees" in r["assistant_text"]
    assert INV.find_product(db, 1, "rice") is None and F.summary(db, 1, *F.period("day"))["expenses_paise"] == 0       # nothing before 'yes'
    r = h(db, sid, "yes", Parsed("CONFIRM")); assert r["committed_transaction_id"].startswith("stock:") and "20 kg of rice" in r["assistant_text"]
    assert INV.stock_level(db, INV.find_product(db, 1, "rice").id) == 20000 and F.summary(db, 1, *F.period("day"))["expenses_paise"] == 80000

def test_voice_purchase_correction_and_cancel(db):
    sid = session(db); h(db, sid, "", Parsed("STOCK_PURCHASE", product="oil", qty_milli=5000, unit="l", amount_paise=60000))
    r = h(db, sid, "", Parsed("CORRECT_PENDING", amount_paise=55000)); assert "550 rupees" in r["assistant_text"]
    h(db, sid, "no", Parsed("CANCEL")); assert INV.find_product(db, 1, "oil") is None and F.summary(db, 1, *F.period("day"))["expenses_paise"] == 0

def test_voice_unit_mismatch_for_existing_product(db):
    INV.create_product(db, 1, "Rice", "kg", opening_milli=1000)
    r = h(db, session(db), "", Parsed("STOCK_PURCHASE", product="rice", qty_milli=2000, unit="l", amount_paise=100)); assert "tracked in kg" in r["assistant_text"] and not r["requires_confirmation"]

def test_voice_sale_with_items_checks_stock_before_asking_to_save(db):
    INV.create_product(db, 1, "Rice", "kg", opening_milli=3000); sid = session(db)
    r = h(db, sid, "", Parsed("RECORD_SALE", customer="Ramesh", amount_paise=10000, received_paise=5000, items=[{"name": "rice", "qty_milli": 5000, "unit": "kg"}]))
    assert "only have 3 kg of Rice" in r["assistant_text"] and not r["requires_confirmation"]
    r = h(db, sid, "", Parsed("RECORD_SALE", customer="Ramesh", amount_paise=10000, received_paise=5000, items=[{"name": "rice", "qty_milli": 2000, "unit": "kg"}]))
    assert "2 kg rice" in r["assistant_text"].lower() and r["requires_confirmation"]
    h(db, sid, "yes", Parsed("CONFIRM")); assert INV.stock_level(db, INV.find_product(db, 1, "rice").id) == 1000

def test_stock_changed_between_preview_and_confirm_is_caught(db):
    p = INV.create_product(db, 1, "Rice", "kg", opening_milli=3000); sid = session(db)
    h(db, sid, "", Parsed("RECORD_SALE", customer="Ramesh", amount_paise=10000, received_paise=10000, items=[{"name": "rice", "qty_milli": 3000, "unit": "kg"}]))
    INV.adjust(db, 1, "adj", p.id, -2000)
    r = h(db, sid, "yes", Parsed("CONFIRM")); assert r["state"] == "ERROR" and "only have 1 kg" in r["assistant_text"] and F.summary(db, 1, *F.period("day"))["sales_paise"] == 0

def test_voice_inventory_queries(db):
    sid = session(db); assert "not added any products" in h(db, sid, "", Parsed("GET_INVENTORY"))["assistant_text"]
    INV.create_product(db, 1, "Rice", "kg", low_milli=5000, opening_milli=3000); INV.create_product(db, 1, "Oil", "l", opening_milli=20000)
    assert "You have 3 kg of Rice" in h(db, sid, "", Parsed("GET_INVENTORY", product="rice"))["assistant_text"]
    assert "do not track salt" in h(db, sid, "", Parsed("GET_INVENTORY", product="salt"))["assistant_text"]
    t = h(db, sid, "", Parsed("GET_INVENTORY"))["assistant_text"]; assert "Rice 3 kg" in t and "Oil 20 l" in t
    assert h(db, sid, "", Parsed("GET_LOW_STOCK"))["assistant_text"] == "Running low: Rice 3 kg."

def test_voice_add_product_flow_and_duplicate(db):
    sid = session(db); r = h(db, sid, "", Parsed("ADD_PRODUCT", product="Sugar")); assert "Which unit" in r["assistant_text"]
    r = h(db, sid, "kilo"); assert r["requires_confirmation"] and "Sugar in kg" in r["assistant_text"]
    h(db, sid, "yes", Parsed("CONFIRM")); assert INV.find_product(db, 1, "sugar").unit == "kg"
    assert "You have 0 kg of Sugar" in h(db, session(db), "", Parsed("ADD_PRODUCT", product="sugar", unit="kg"))["assistant_text"]

def test_rule_parser_inventory_fallbacks():
    p = parse("I bought 20 kilos of rice for 800 rupees"); assert (p.intent, p.product, p.qty_milli, p.unit, p.amount_paise) == ("STOCK_PURCHASE", "rice", 20000, "kg", 80000)
    p = parse("Ramesh bought 2 kilos of rice for 100 and paid 40"); assert (p.intent, p.amount_paise, p.received_paise, p.items) == ("RECORD_SALE", 10000, 4000, [{"name": "rice", "qty_milli": 2000, "unit": "kg"}])
    assert parse("how much rice do I have").product == "rice" and parse("what is running low").intent == "GET_LOW_STOCK"

def test_voice_endpoint_with_groq_stock_purchase(client, mock_providers, db):
    mock_providers["groq"] = {"intent": "RECORD_STOCK_PURCHASE", "product_name": "rice", "quantity": 20, "unit": "kilos", "amount": 800}
    sid = client.post("/api/v1/voice/sessions").json()["session_id"]
    r = client.post(f"/api/v1/voice/sessions/{sid}/turn", data={"request_id": "1", "text_hint": "I bought 20 kilos of rice for 800 rupees"}).json()
    assert r["understanding"] == "groq" and r["requires_confirmation"] and r["intent"] == "inventory" and r["transaction_preview"]["amount"] == 800
    client.post(f"/api/v1/voice/sessions/{sid}/turn", data={"request_id": "2", "control": "confirm"})
    assert client.get("/api/v1/products").json()[0]["level"] == 20

def test_llm_cannot_invent_quantity_for_money_only_sale(client, mock_providers):
    mock_providers["groq"] = {"intent": "RECORD_SALE", "customer_name": "Ramesh", "total_amount": 800, "received_amount": 500, "items": [{"name": "rice", "quantity": -3, "unit": "kg"}]}
    sid = client.post("/api/v1/voice/sessions").json()["session_id"]
    r = client.post(f"/api/v1/voice/sessions/{sid}/turn", data={"request_id": "1", "text_hint": "Ramesh bought groceries worth 800 and paid 500"}).json()
    assert r["understanding"] == "rules" and r["understanding_note"] == "invalid_output" and r["requires_confirmation"]   # invalid item rejected, safe fallback
