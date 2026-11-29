import pytest
from app import conversation as C, finance as F
from app.parser import Parsed

def session(db, lang="en"): return C.new_session(db, 1, lang).id
def h(db, sid, text="", parsed=None, **kw): return C.handle(db, sid, text, parsed, **kw)
def totals(db): return F.summary(db, 1, *F.period("day"))

def pending_expense(db, sid, amount=50000):
    return h(db, sid, "I spent 500 on vegetables", Parsed("RECORD_EXPENSE", amount_paise=amount, description="vegetables"))

@pytest.mark.parametrize("utterance", ["not yes", "don't save it", "no", "wrong", "yes but wait no"])
def test_negated_or_ambiguous_never_confirms(db, utterance):
    from app.parser import parse
    sid = session(db); pending_expense(db, sid)
    r = h(db, sid, utterance, parse(utterance))
    assert r["committed_transaction_id"] is None and totals(db)["expenses_paise"] == 0

def test_correction_invalidates_previous_preview(db):
    sid = session(db); pending_expense(db, sid)
    first_nonce = db.get(C.VoiceSession, sid).pending_transaction["nonce"]
    r = h(db, sid, "change it to 400", Parsed("CORRECT_PENDING", amount_paise=40000))
    assert "400 rupees" in r["assistant_text"] and r["requires_confirmation"]
    assert db.get(C.VoiceSession, sid).pending_transaction["nonce"] != first_nonce
    assert totals(db)["expenses_paise"] == 0
    h(db, sid, "yes", Parsed("CONFIRM")); assert totals(db)["expenses_paise"] == 40000

def test_sale_correction_ambiguity_asks_which_amount(db):
    sid = session(db); h(db, sid, "", Parsed("RECORD_SALE", customer="Ramesh", amount_paise=80000, received_paise=50000))
    r = h(db, sid, "change it to 400", Parsed("CORRECT_PENDING", amount_paise=40000))
    assert "total or the amount paid" in r["assistant_text"]
    r = h(db, sid, "change the paid amount to 400", Parsed("CORRECT_PENDING", amount_paise=40000, field="received"))
    assert "paid 400 rupees" in r["assistant_text"] and "400 rupees remaining" in r["assistant_text"]

def test_missing_payment_amount_is_never_assumed(db):
    F.record_sale(db, 1, "s", 80000, 50000, "Ramesh")
    sid = session(db)
    r = h(db, sid, "", Parsed("RECORD_PAYMENT", customer="Ramesh"))
    assert r["state"] == "CLARIFICATION_REQUIRED" and "How much did Ramesh pay" in r["assistant_text"]
    r = h(db, sid, "200 rupees"); assert r["requires_confirmation"] and "payment of 200 rupees" in r["assistant_text"]
    r = h(db, sid, "yes", Parsed("CONFIRM")); assert "100 rupees remaining" in r["assistant_text"]

def test_overpayment_triggers_clarification_not_loop(db):
    F.record_sale(db, 1, "s", 30000, 0, "Ramesh"); sid = session(db)
    r = h(db, sid, "", Parsed("RECORD_PAYMENT", customer="Ramesh", amount_paise=50000))
    assert r["state"] == "CLARIFICATION_REQUIRED" and "300 rupees" in r["assistant_text"]
    r = h(db, sid, "200"); assert r["requires_confirmation"]
    r = h(db, sid, "yes", Parsed("CONFIRM")); assert r["committed_transaction_id"].startswith("payment:")

def test_customer_name_slot_filling(db):
    sid = session(db)
    r = h(db, sid, "", Parsed("RECORD_SALE", amount_paise=80000, received_paise=20000))
    assert "Who is the customer" in r["assistant_text"]
    r = h(db, sid, "Ramesh"); assert r["requires_confirmation"] and "Ramesh purchased" in r["assistant_text"]
    h(db, sid, "yes", Parsed("CONFIRM")); assert F.outstanding(db, F.find_customers(db, 1, "Ramesh")[0].id) == 60000

def test_unknown_customer_for_payment(db):
    r = h(db, session(db), "", Parsed("RECORD_PAYMENT", customer="Nobody", amount_paise=100))
    assert "could not find" in r["assistant_text"] and totals(db)["received_paise"] == 0

def test_unrelated_question_keeps_pending(db):
    sid = session(db); pending_expense(db, sid)
    r = h(db, sid, "how much business", Parsed("GET_SUMMARY", period="day")); assert r["requires_confirmation"] and "total sales" in r["assistant_text"]
    assert h(db, sid, "yes", Parsed("CONFIRM"))["committed_transaction_id"]

def test_cancel_changes_nothing(db):
    sid = session(db); pending_expense(db, sid); h(db, sid, "cancel", Parsed("CANCEL"))
    assert totals(db)["expenses_paise"] == 0 and h(db, sid, "yes", Parsed("CONFIRM"))["committed_transaction_id"] is None

def test_expired_session_cannot_commit(db):
    from datetime import datetime, timedelta, timezone
    sid = session(db); pending_expense(db, sid)
    s = db.get(C.VoiceSession, sid); s.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1); db.commit()
    r = h(db, sid, "yes", Parsed("CONFIRM")); assert r["error"] == "session_expired" and totals(db)["expenses_paise"] == 0

def test_edit_expense_by_voice(db):
    F.record_expense(db, 1, "e", 50000, "vegetables"); sid = session(db)
    r = h(db, sid, "", Parsed("EDIT_TRANSACTION", description="vegetables", old_paise=50000, amount_paise=40000, target_type="expense"))
    assert "from 500 rupees to 400 rupees" in r["assistant_text"]
    h(db, sid, "yes", Parsed("CONFIRM")); assert totals(db)["expenses_paise"] == 40000

def test_edit_with_multiple_matches_asks(db):
    F.record_expense(db, 1, "e1", 50000, "vegetables"); F.record_expense(db, 1, "e2", 30000, "vegetables")
    r = h(db, session(db), "", Parsed("EDIT_TRANSACTION", description="vegetables", amount_paise=100, target_type="expense"))
    assert "2 matching" in r["assistant_text"]

def test_reverse_sale_updates_everything(db):
    s = F.record_sale(db, 1, "s", 80000, 50000, "Ramesh"); sid = session(db)
    r = h(db, sid, "", Parsed("REVERSE_TRANSACTION", target_type="sale", amount_paise=80000)); assert r["requires_confirmation"]
    h(db, sid, "yes", Parsed("CONFIRM"))
    t = totals(db); assert (t["sales_paise"], t["received_paise"], t["outstanding_paise"]) == (0, 0, 0)
    from app.db import AuditLog; from sqlalchemy import select
    assert db.scalar(select(AuditLog).where(AuditLog.action == "reverse", AuditLog.transaction_id == s.id))

def test_cannot_reverse_sale_with_later_payments(db):
    s = F.record_sale(db, 1, "s", 80000, 50000, "Ramesh"); F.record_payment(db, 1, "p", F.find_customers(db, 1, "Ramesh")[0].id, 10000)
    with pytest.raises(F.FinanceError): F.void_transaction(db, 1, "sale", s.id)

def test_reversing_payment_restores_balance(db):
    F.record_sale(db, 1, "s", 80000, 0, "Ramesh"); c = F.find_customers(db, 1, "Ramesh")[0]; p = F.record_payment(db, 1, "p", c.id, 30000)
    assert F.outstanding(db, c.id) == 50000; F.void_transaction(db, 1, "payment", p.id); assert F.outstanding(db, c.id) == 80000

@pytest.mark.parametrize("lang,word", [("hi", "रुपये"), ("te", "రూపాయలు"), ("ta", "ரூபாய்"), ("kn", "ರೂಪಾಯಿ")])
def test_localized_confirmations_keep_numbers_and_names(db, lang, word):
    r = h(db, session(db, lang), "", Parsed("RECORD_SALE", customer="Ramesh", amount_paise=80000, received_paise=50000))
    t = r["assistant_text"]; assert "Ramesh" in t and "800" in t and "500" in t and "300" in t and word in t

def test_language_switch_command(db):
    r = h(db, session(db), "", Parsed("CHANGE_LANGUAGE", lang="hi")); assert r["ui_action"] == {"type": "language", "code": "hi"} and r["language"] == "hi"

def test_navigation_command(db):
    r = h(db, session(db), "", Parsed("NAVIGATE", target="reports")); assert r["ui_action"] == {"type": "navigate", "to": "/reports"}

def test_turn_request_id_replay_does_not_duplicate(client, db):
    sid = client.post("/api/v1/voice/sessions").json()["session_id"]
    f = lambda **d: client.post(f"/api/v1/voice/sessions/{sid}/turn", data=d).json()
    f(request_id="1", text_hint="I spent 400 rupees on vegetables")
    a = f(request_id="2", control="confirm"); b = f(request_id="2", control="confirm")
    assert a == b and a["committed_transaction_id"] and totals(db)["expenses_paise"] == 40000
