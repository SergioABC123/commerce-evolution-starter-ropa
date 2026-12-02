"""Marketplace contract and retry semantics stay unchanged: orders are regular."""
from sqlalchemy import func, select

from store.db import get_session
from store.models import Order, Product
from store.payments import FakePaymentProcessor


def test_existing_marketplace_payload_remains_regular_and_idempotent(client, app, monkeypatch):
    calls = []
    monkeypatch.setattr(FakePaymentProcessor, "charge", lambda *a: calls.append(a))
    payload = {
        "external_order_id": "market-gift-compat-1",
        "buyer": {"name": "Market Buyer", "email": "buyer@market.test"},
        "shipping": {"fulfillment_method": "pickup"},
        "items": [{"sku": "TEST-1", "quantity": 2}],
    }
    first = client.post("/api/marketplace/orders", json=payload)
    second = client.post("/api/marketplace/orders", json=payload)
    assert first.status_code == 201 and second.status_code == 200
    assert first.json["order_id"] == second.json["order_id"]
    assert calls == []
    with app.app_context():
        db = get_session()
        order = db.scalar(select(Order))
        assert order.order_source == "marketplace"
        assert order.is_gift is False and order.gift_message == ""
        assert db.scalar(select(func.count()).select_from(Order)) == 1
        assert db.scalar(select(Product).where(Product.sku == "TEST-1")).stock_quantity == 3
