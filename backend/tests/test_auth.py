"""Login + isolation: one kirana store must never see or change another store's data."""
import os
import tempfile
import uuid

os.environ.setdefault("DATABASE_URL", f"sqlite:///{tempfile.mkdtemp()}/auth.db")
os.environ.setdefault("SEED_DEMO", "true")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def signup(client, name, sample=False):
    lid = "9" + uuid.uuid4().hex[:9]
    r = client.post("/api/auth/signup", json={"shop_name": name, "owner_name": "Owner", "login_id": lid, "password": "secret1", "sample_data": sample})
    assert r.status_code == 200, r.text
    return lid, {"Authorization": "Bearer " + r.json()["token"]}


def test_routes_need_login(client):
    for path in ("/api/dashboard", "/api/customers", "/api/products", "/api/transactions", "/api/reminders"):
        assert client.get(path).status_code == 401
    assert client.get("/api/dashboard", headers={"Authorization": "Bearer junk"}).status_code == 401


def test_signup_login_validation(client):
    lid, _ = signup(client, "Gupta General Store")
    assert client.post("/api/auth/login", json={"login_id": lid, "password": "wrong"}).status_code == 401
    ok = client.post("/api/auth/login", json={"login_id": lid, "password": "secret1"})
    assert ok.status_code == 200 and ok.json()["shop"]["name"] == "Gupta General Store"
    assert client.post("/api/auth/signup", json={"shop_name": "X Store", "login_id": lid, "password": "secret1"}).status_code == 409
    assert client.post("/api/auth/signup", json={"shop_name": "X Store", "login_id": "99999", "password": "123"}).status_code == 400


def test_new_shop_starts_empty_and_demo_is_separate(client):
    _, h = signup(client, "Naya Store")
    d = client.get("/api/dashboard", headers=h).json()
    assert d["today"]["sales"] == 0 and d["pending_udhaar"]["total"] == 0 and client.get("/api/customers", headers=h).json() == []
    demo = client.post("/api/auth/login", json={"login_id": "demo", "password": "demo123"}).json()
    dh = {"Authorization": "Bearer " + demo["token"]}
    assert len(client.get("/api/customers", headers=dh).json()) >= 5


def test_shops_cannot_see_or_touch_each_other(client):
    _, a = signup(client, "Shop A")
    _, b = signup(client, "Shop B")
    ca = client.post("/api/customers", json={"name": "Ramesh"}, headers=a).json()
    # shop B has its own Ramesh – the voice assistant must use B's, not A's
    cb = client.post("/api/customers", json={"name": "Ramesh"}, headers=b).json()
    assert ca["id"] != cb["id"]

    client.post("/api/transactions", json={"type": "udhaar", "amount": 500, "customer_id": ca["id"]}, headers=a)
    assert client.get("/api/dashboard", headers=a).json()["pending_udhaar"]["total"] == 500
    assert client.get("/api/dashboard", headers=b).json()["pending_udhaar"]["total"] == 0
    assert client.get("/api/transactions", headers=b).json() == []

    # direct access with the other shop's ids is "not found"
    assert client.get(f"/api/customers/{ca['id']}", headers=b).status_code == 404
    assert client.delete(f"/api/customers/{ca['id']}", headers=b).status_code == 404
    assert client.post("/api/transactions", json={"type": "udhaar", "amount": 99, "customer_id": ca["id"]}, headers=b).status_code >= 400
    tx = client.get("/api/transactions", headers=a).json()[0]
    assert client.delete(f"/api/transactions/{tx['id']}", headers=b).status_code == 404

    # voice assistant works inside the shop only
    r = client.post("/api/interpret", json={"text": "Ramesh ke 200 udhaar likho", "lang": "hn"}, headers=b).json()
    assert r["kind"] == "confirm" and r["entities"]["customer_id"] == cb["id"]
    assert client.get("/api/dashboard", headers=a).json()["pending_udhaar"]["total"] == 500
