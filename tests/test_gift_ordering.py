"""Shared service validates gift metadata without duplicating ordering behavior."""
import pytest
from sqlalchemy import func, select

from store.db import get_session
from store.models import Order, Product
from store.ordering import OrderRequest, OrderingError, RequestedItem, place_order


def _request(**kw):
    fields = dict(customer_name="Gift Buyer", customer_email="gift@example.com",
                  shipping_address="", fulfillment_method="pickup",
                  items=(RequestedItem("TEST-1", 1),))
    fields.update(kw)
    return OrderRequest(**fields)


def test_gift_request_saves_message_and_inventory(app):
    with app.app_context():
        db = get_session()
        charged = []
        result = place_order(db, _request(is_gift=True, gift_message="Happy birthday!"),
                             lambda total: charged.append(total) or "payment")
        assert result.created
        assert result.order.is_gift is True
        assert result.order.gift_message == "Happy birthday!"
        assert charged == [10000]
        assert db.scalar(select(Product).where(Product.sku == "TEST-1")).stock_quantity == 4


def test_regular_order_cannot_keep_orphan_gift_message(app):
    with app.app_context():
        result = place_order(get_session(), _request(is_gift=False, gift_message="Ignored"), lambda total: "payment")
        assert result.order.is_gift is False
        assert result.order.gift_message == ""


def test_exactly_200_characters_is_allowed(app):
    with app.app_context():
        result = place_order(get_session(), _request(is_gift=True, gift_message="x" * 200), lambda total: "payment")
        assert len(result.order.gift_message) == 200


def test_201_characters_rejected_before_payment_and_inventory(app):
    with app.app_context():
        db = get_session()
        with pytest.raises(OrderingError, match="200 characters"):
            place_order(db, _request(is_gift=True, gift_message="x" * 201),
                        lambda _: pytest.fail("must not charge"))
        assert db.scalar(select(func.count()).select_from(Order)) == 0
        assert db.scalar(select(Product).where(Product.sku == "TEST-1")).stock_quantity == 5


def test_service_rejects_marketplace_gift_metadata(app):
    with app.app_context():
        with pytest.raises(OrderingError, match="Marketplace orders"):
            place_order(get_session(), _request(source="marketplace", marketplace_order_id="ref-1",
                                                is_gift=True), lambda total: "already_paid")
