"""The order detail and history visibly identify gifts and safely render messages."""

def _gift(client, product_id, is_gift=True, message="Congratulations!"):
    client.post(f"/cart/add/{product_id}")
    values = {"customer_name": "Buyer", "customer_email": "buyer@example.com",
              "shipping_address": "", "fulfillment_method": "pickup", "payment_token": "tok_success"}
    if is_gift:
        values.update(is_gift="1", gift_message=message)
    response = client.post("/checkout", data=values, follow_redirects=True)
    assert response.status_code == 200
    return response


def test_gift_message_appears_in_confirmation_and_history(client, first_product_id):
    detail = _gift(client, first_product_id)
    history = client.get("/orders")
    assert b"Gift order" in detail.data and b"Gift order" in history.data
    assert b"Congratulations!" in detail.data and b"Congratulations!" in history.data
    assert b"Gift message:" in history.data


def test_gift_message_html_is_escaped_in_both_views(client, first_product_id):
    message = "<script>alert(1)</script>"
    detail = _gift(client, first_product_id, message=message)
    history = client.get("/orders")
    assert message.encode() not in detail.data
    assert message.encode() not in history.data
    assert b"&lt;script&gt;" in detail.data and b"&lt;script&gt;" in history.data
