from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_root_returns_service_name():
    resp = client.get("/")
    assert resp.status_code == 200
    assert resp.json()["service"] == "orders-api"


def test_health_is_ok():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_create_and_get_order():
    created = client.post("/orders", json={"item": "keyboard", "qty": 2})
    assert created.status_code == 201
    order_id = created.json()["id"]

    fetched = client.get(f"/orders/{order_id}")
    assert fetched.status_code == 200
    assert fetched.json()["item"] == "keyboard"


def test_missing_order_returns_404():
    resp = client.get("/orders/99999")
    assert resp.status_code == 404
