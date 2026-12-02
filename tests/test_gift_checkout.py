"""Checkout gift selection: gift, regular, validation and unchanged payment flow."""
from sqlalchemy import func, select

from store.db import get_session
from store.models import Order, Product
from store.payments import FakePaymentProcessor


def _place(client, product_id, extra=None):
    client.post(f"/cart/add/{product_id}")
    payload = dict(
        customer_name="Web Buyer",
        customer_email="web@example.com",
        shipping_address="",
        fulfillment_method="pickup",
        payment_token="tok_success",
    )
    payload.update(extra or {})
    return client.post("/checkout", data=payload, follow_redirects=True)


def test_checkout_form_exposes_gift_fields(client, first_product_id):
    client.post(f"/cart/add/{first_product_id}")
    html = client.get("/checkout").data
    assert b'name="is_gift"' in html
    assert b'name="gift_message"' in html
    assert b'maxlength="200"' in html


def test_web_gift_checkout_saves_optional_message(client, app, first_product_id):
    page = _place(client, first_product_id, {"is_gift": "1", "gift_message": "Enjoy your present!"})
    assert page.status_code == 200
    assert b"Order #1" in page.data
    assert b"Order placed successfully." in page.data
    with app.app_context():
        db = get_session()
        order = db.scalar(select(Order))
        assert order.is_gift is True and order.gift_message == "Enjoy your present!"
        assert db.get(Product, first_product_id).stock_quantity == 4


def test_web_gift_without_message_is_valid(client, app, first_product_id):
    page = _place(client, first_product_id, {"is_gift": "1"})
    assert page.status_code == 200
    assert b"Order #1" in page.data
    with app.app_context():
        order = get_session().scalar(select(Order))
        assert order.is_gift is True and order.gift_message == ""


def test_web_regular_order_remains_regular(client, app, first_product_id):
    page = _place(client, first_product_id, {"gift_message": "do not save"})
    assert page.status_code == 200
    assert b"Order #1" in page.data
    assert b"Gift order" not in page.data
    with app.app_context():
        order = get_session().scalar(select(Order))
        assert order.is_gift is False and order.gift_message == ""


def test_too_long_gift_message_rejected_without_charge(client, app, first_product_id, monkeypatch):
    charges = []
    original = FakePaymentProcessor.charge

    def charged(self, amount, token):
        charges.append(amount)
        return original(self, amount, token)

    monkeypatch.setattr(FakePaymentProcessor, "charge", charged)
    page = _place(client, first_product_id, {"is_gift": "1", "gift_message": "A" * 201})
    assert b"200 characters" in page.data
    assert charges == []
    with app.app_context():
        db = get_session()
        assert db.scalar(select(func.count()).select_from(Order)) == 0
        assert db.get(Product, first_product_id).stock_quantity == 5
