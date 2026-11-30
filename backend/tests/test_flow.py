"""End-to-end checks of the voice flow against a throw-away SQLite database."""
import os
import tempfile
import uuid

_tmp = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp}/test.db"
os.environ["SEED_DEMO"] = "true"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


@pytest.fixture(scope="module")
def c():
    with TestClient(app) as client:
        r = client.post("/api/auth/login", json={"login_id": "demo", "password": "demo123"})
        assert r.status_code == 200, r.text
        client.headers["Authorization"] = "Bearer " + r.json()["token"]
        yield client


def say(c, text, lang="hn", pending=None):
    r = c.post("/api/interpret", json={"text": text, "lang": lang, "pending": pending})
    assert r.status_code == 200, r.text
    return r.json()


def confirm(c, res, lang="hn", text=None):
    r = c.post("/api/execute", json={"intent": res["intent"], "entities": res["entities"], "lang": lang,
                                       "raw_text": text, "client_id": str(uuid.uuid4())})
    assert r.status_code == 200, r.text
    return r.json()


def bal(c, name):
    return next(x for x in c.get("/api/customers").json() if x["name"] == name)["balance"]


def test_udhaar_example_from_brief(c):
    assert bal(c, "Ramesh") == 700
    res = say(c, "Ramesh ne 500 rupaye udhaar liye.")
    assert res["kind"] == "confirm" and res["intent"] == "udhaar"
    assert "Ramesh ke account mein ₹500 udhaar add kar doon?" == res["reply"]
    assert res["preview"]["balance_after"] == 1200
    assert bal(c, "Ramesh") == 700  # nothing saved before confirmation
    done = confirm(c, res)
    assert done["reply"] == "Done! Ramesh ka total udhaar ab ₹1,200 hai."
    assert bal(c, "Ramesh") == 1200


def test_voice_yes_flow_and_no_double_save(c):
    res = say(c, "Mohan ne 100 udhaar liye")
    assert res["kind"] == "confirm"
    yes = say(c, "haan", pending=res["pending"])
    assert yes["kind"] == "yes"
    cid = str(uuid.uuid4())
    body = {"intent": res["intent"], "entities": res["entities"], "lang": "hn", "client_id": cid}
    a = c.post("/api/execute", json=body).json()
    b = c.post("/api/execute", json=body).json()
    assert b.get("duplicate") and a["balance"] == 550 == bal(c, "Mohan Lal")


def test_repayment(c):
    before = bal(c, "Sita")
    res = say(c, "Sita ne 300 rupaye udhaar chuka diye.")
    assert res["intent"] == "repayment"
    confirm(c, res)
    assert bal(c, "Sita") == before - 300


def test_missing_amount_asks_followup_and_cancel(c):
    res = say(c, "Ramesh ne udhaar liya")
    assert res["kind"] == "clarify" and res["missing"] == "amount"
    assert res["reply"].startswith("Kitna paisa add karna hai?")
    res2 = say(c, "paanch sau", pending=res["pending"])
    assert res2["kind"] == "confirm" and res2["entities"]["amount"] == 500
    cancel = say(c, "nahi", pending=res2["pending"])
    assert cancel["kind"] == "cancelled"


def test_correction_during_confirm(c):
    res = say(c, "Abdul ne 200 udhaar liye")
    fixed = say(c, "nahi 250 rupaye", pending=res["pending"])
    assert fixed["kind"] == "confirm" and fixed["entities"]["amount"] == 250


def test_unknown_name_is_flagged_not_silent(c):
    res = say(c, "Pintu ne 100 udhaar liye")
    assert res["kind"] == "confirm" and res["preview"]["new_customer"] and res["preview"]["warnings"]


def test_ambiguous_name_asks(c):
    res = say(c, "Ramesa ne ek sau udhaar liye")  # accent variant of Ramesh -> match or ask, never a silent new customer
    assert res["kind"] == "clarify" or res["entities"]["customer_name"] == "Ramesh"
    if res["kind"] == "clarify":
        assert "Ramesh" in res["options"]
        res = say(c, "Ramesh", pending=res["pending"])
        assert res["kind"] == "confirm" and res["entities"]["customer_name"] == "Ramesh" and res["entities"]["amount"] == 100
    res = say(c, "Sunia ne 100 udhaar liye")  # between Sita / Sunita -> ask or match, never silently new
    assert res["kind"] in ("clarify", "confirm")


def test_stock_add_and_hindi(c):
    p = next(x for x in c.get("/api/products").json() if x["name"] == "Chawal")
    res = say(c, "10 kilo chawal stock mein add karo.")
    assert res["intent"] == "stock_add" and res["preview"]["stock_after"] == p["stock"] + 10
    confirm(c, res)
    p2 = next(x for x in c.get("/api/products").json() if x["name"] == "Chawal")
    assert p2["stock"] == p["stock"] + 10
    res = say(c, "5 किलो चावल स्टॉक में जोड़ो", lang="hi")
    assert res["intent"] == "stock_add" and "स्टॉक में जोड़ दूँ" in res["reply"]


def test_queries(c):
    r = say(c, "Aaj ki total sale kitni hui?")
    assert r["kind"] == "answer" and "Aaj ki total bikri" in r["reply"]
    assert say(c, "Ramesh ka kitna udhaar baaki hai")["kind"] == "answer"
    assert say(c, "kya kam hai stock mein")["intent"] == "low_stock"
    assert say(c, "aaj ka hisab")["intent"] == "summary"
    assert say(c, "total sale today", lang="en")["kind"] == "answer"


def test_reminder(c):
    res = say(c, "Kal subah doodh mangwana yaad dilana.")
    assert res["intent"] == "reminder" and res["entities"]["text"] == "Doodh mangwana"
    assert "Kal subah 9:00 baje" in res["reply"]
    out = confirm(c, res)
    assert out["reminder"]["text"] == "Doodh mangwana"


def test_edit_and_delete_keep_balances_consistent(c):
    start = bal(c, "Geeta Devi")
    tx = c.post("/api/transactions", json={"type": "udhaar", "amount": 100, "customer_id": next(x for x in c.get("/api/customers").json() if x["name"] == "Geeta Devi")["id"]}).json()
    assert bal(c, "Geeta Devi") == start + 100
    c.patch(f"/api/transactions/{tx['id']}", json={"amount": 250})
    assert bal(c, "Geeta Devi") == start + 250
    c.delete(f"/api/transactions/{tx['id']}")
    assert bal(c, "Geeta Devi") == start


def test_sale_reduces_stock_and_delete_restores(c):
    p = next(x for x in c.get("/api/products").json() if x["name"] == "Atta")
    tx = c.post("/api/transactions", json={"type": "sale", "amount": 90, "product_id": p["id"], "quantity": 2}).json()
    now = next(x for x in c.get("/api/products").json() if x["name"] == "Atta")["stock"]
    assert now == p["stock"] - 2
    c.delete(f"/api/transactions/{tx['id']}")
    assert next(x for x in c.get("/api/products").json() if x["name"] == "Atta")["stock"] == p["stock"]


def test_dashboard_and_summary(c):
    d = c.get("/api/dashboard").json()
    assert d["today"]["sales"] > 0 and d["pending_udhaar"]["total"] > 0 and len(d["week"]) == 7 and d["low_stock"]
    assert c.get("/api/summary?period=weekly").json()["totals"]["sales"] > 0


def test_unknown_gibberish(c):
    assert say(c, "blah blah xyz")["kind"] == "unknown"
