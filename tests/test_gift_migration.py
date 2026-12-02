"""Historical M3 orders survive the additive gift migration."""
from sqlalchemy import create_engine, select

from store import create_app
from store.db import get_session
from store.models import Order


def test_m3_orders_become_regular_orders_without_data_loss(tmp_path):
    path = tmp_path / "old_m3.db"
    engine = create_engine(f"sqlite+pysqlite:///{path}")
    with engine.begin() as connection:
        connection.exec_driver_sql('''CREATE TABLE orders (
            id INTEGER PRIMARY KEY,
            customer_name VARCHAR(120) NOT NULL,
            customer_email VARCHAR(160) NOT NULL,
            shipping_address TEXT NOT NULL,
            order_source VARCHAR(30) NOT NULL,
            marketplace_order_id VARCHAR(120),
            fulfillment_method VARCHAR(30) NOT NULL,
            subtotal_cents INTEGER NOT NULL,
            shipping_cents INTEGER NOT NULL,
            total_cents INTEGER NOT NULL,
            payment_reference VARCHAR(80) NOT NULL,
            status VARCHAR(30) NOT NULL,
            created_at DATETIME NOT NULL
        )''')
        connection.exec_driver_sql('''INSERT INTO orders VALUES
            (8,'Previous buyer','old@example.com','Old Street','storefront',NULL,
             'express',10000,19900,29900,'pay_legacy','confirmed','2026-11-27 10:00:00')''')
        connection.exec_driver_sql('''INSERT INTO orders VALUES
            (9,'Market buyer','market@example.com','','marketplace','ext-old-9',
             'pickup',10000,0,10000,'marketplace_old','confirmed','2026-11-27 11:00:00')''')
    engine.dispose()

    # Repeated startup must not fail or alter old records.
    for _ in range(2):
        app = create_app({"TESTING": True, "DATABASE": str(path)})
        try:
            with app.app_context():
                orders = get_session().scalars(select(Order).order_by(Order.id)).all()
                assert len(orders) == 2
                assert all(order.is_gift is False and order.gift_message == "" for order in orders)
                assert (orders[0].id, orders[0].fulfillment_method, orders[0].payment_reference) == (8, "express", "pay_legacy")
                assert (orders[1].id, orders[1].marketplace_order_id, orders[1].order_source) == (9, "ext-old-9", "marketplace")
        finally:
            app.extensions["store_engine"].dispose()
