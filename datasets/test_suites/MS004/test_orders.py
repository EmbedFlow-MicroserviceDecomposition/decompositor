import pytest

from conftest import UNKNOWN_ID, later, poll, stays


# creation and the create-order saga

def test_order_is_approved(api, consumer, restaurant):
    order_id = api.create_order(consumer, restaurant)
    assert isinstance(order_id, int)
    api.wait_state(order_id, "APPROVED")


def test_order_details_through_gateway(api, consumer, restaurant):
    order_id = api.approved_order(consumer, restaurant)
    assert api.ok(api.get("gateway", f"/orders/{order_id}")) == {
        "orderInfo": {"orderId": str(order_id), "state": "APPROVED"}}


@pytest.mark.split_view
@pytest.mark.parametrize("items,total", [
    ((("m1", 1),), "12.34"),
    ((("m1", 2), ("m2", 3)), "35.18"),
    ((("m1", 1000),), "12340.00"),
    ((("m1", 0),), "0.00"),
])
def test_order_total(api, consumer, restaurant, items, total):
    order_id = api.approved_order(consumer, restaurant, items)
    order = api.ok(api.get("order", f"/orders/{order_id}"))
    assert order == {"orderId": order_id, "state": "APPROVED", "orderTotal": total}


@pytest.mark.quirk
@pytest.mark.split_view
def test_negative_quantity_is_accepted(api, consumer, restaurant):
    order_id = api.approved_order(consumer, restaurant, (("m1", -2),))
    assert api.ok(api.get("order", f"/orders/{order_id}"))["orderTotal"] == "-24.68"


@pytest.mark.quirk
def test_empty_line_items_are_accepted(api, consumer, restaurant):
    api.wait_state(api.create_order(consumer, restaurant, ()), "APPROVED")


@pytest.mark.quirk
def test_delivery_time_in_the_past_is_accepted(api, consumer, restaurant):
    body = api.order_body(consumer, restaurant, deliveryTime=later(-48))
    order_id = api.ok(api.post("gateway", "/orders", json=body))["orderId"]
    api.wait_state(order_id, "APPROVED")


@pytest.mark.parametrize("bad_consumer", [UNKNOWN_ID, 0])
def test_order_for_unknown_consumer_is_rejected(api, restaurant, bad_consumer):
    order_id = api.create_order(bad_consumer, restaurant)
    api.wait_state(order_id, "REJECTED")


@pytest.mark.quirk
def test_order_for_unknown_restaurant_is_500(api, consumer):
    r = api.post("gateway", "/orders", json=api.order_body(consumer, UNKNOWN_ID))
    assert r.status_code == 500


@pytest.mark.quirk
def test_order_for_unknown_menu_item_is_500(api, consumer, restaurant):
    r = api.post("gateway", "/orders", json=api.order_body(consumer, restaurant, (("nope", 1),)))
    assert r.status_code == 500
    assert api.history(consumer)["orders"] == []


@pytest.mark.quirk
def test_order_without_line_items_field_is_500(api, consumer, restaurant):
    body = api.order_body(consumer, restaurant)
    del body["lineItems"]
    assert api.post("gateway", "/orders", json=body).status_code == 500


@pytest.mark.parametrize("field,value", [("deliveryTime", "tomorrow"), ("consumerId", "abc"), ("lineItems", "x")])
def test_order_with_wrongly_typed_field_is_400(api, consumer, restaurant, field, value):
    body = api.order_body(consumer, restaurant)
    body[field] = value
    assert api.post("gateway", "/orders", json=body).status_code == 400


def test_order_malformed_body_is_400(api):
    r = api.post("gateway", "/orders", content=b"{", headers={"Content-Type": "application/json"})
    assert r.status_code == 400


@pytest.mark.parametrize("order_id", [UNKNOWN_ID, -1])
def test_get_unknown_order_is_404(api, order_id):
    assert api.get("gateway", f"/orders/{order_id}").status_code == 404


@pytest.mark.split_view
def test_get_unknown_order_at_order_view_is_404(api):
    assert api.get("order", f"/orders/{UNKNOWN_ID}").status_code == 404


# cancel

def test_cancel_approved_order(api, consumer, restaurant):
    order_id = api.approved_order(consumer, restaurant, (("m1", 2),))
    body = api.ok(api.cancel(order_id))
    # The response is the order as it was before the cancel saga ran.
    assert body == {"orderId": order_id, "state": "APPROVED", "orderTotal": "24.68"}
    api.wait_state(order_id, "CANCELLED")


def test_cancel_twice_stays_cancelled(api, consumer, restaurant):
    order_id = api.approved_order(consumer, restaurant)
    api.ok(api.cancel(order_id))
    api.wait_state(order_id, "CANCELLED")
    assert api.ok(api.cancel(order_id))["state"] == "CANCELLED"
    stays(lambda: api.order_state(order_id), "CANCELLED")


def test_cancel_rejected_order_stays_rejected(api, restaurant):
    order_id = api.create_order(UNKNOWN_ID, restaurant)
    api.wait_state(order_id, "REJECTED")
    assert api.ok(api.cancel(order_id))["state"] == "REJECTED"
    stays(lambda: api.order_state(order_id), "REJECTED")


@pytest.mark.parametrize("order_id", [UNKNOWN_ID, -1])
def test_cancel_unknown_order_is_404(api, order_id):
    assert api.cancel(order_id).status_code == 404


# revise

def test_revise_quantities(api, consumer, restaurant):
    order_id = api.approved_order(consumer, restaurant, (("m1", 1), ("m2", 1)))
    body = api.ok(api.revise(order_id, {"m1": 3, "m2": 2}))
    # The response is the order as it was before the revise saga ran.
    assert body == {"orderId": order_id, "state": "APPROVED", "orderTotal": "15.84"}
    # A second revision with the same quantities reports the revised total.
    poll_total = lambda: api.ok(api.revise(order_id, {"m1": 3, "m2": 2}))["orderTotal"]
    poll(poll_total, lambda t: t == "44.02", what="revised total")
    api.wait_state(order_id, "APPROVED")


@pytest.mark.split_view
def test_revised_total_at_order_view(api, consumer, restaurant):
    order_id = api.approved_order(consumer, restaurant)
    api.ok(api.revise(order_id, {"m1": 5}))
    api.wait_total(order_id, "61.70")


def test_revise_cancelled_order_stays_cancelled(api, consumer, restaurant):
    order_id = api.approved_order(consumer, restaurant)
    api.ok(api.cancel(order_id))
    api.wait_state(order_id, "CANCELLED")
    assert api.ok(api.revise(order_id, {"m1": 4}))["orderTotal"] == "12.34"
    stays(lambda: api.order_state(order_id), "CANCELLED")


@pytest.mark.parametrize("order_id", [UNKNOWN_ID, -1])
def test_revise_unknown_order_is_404(api, order_id):
    assert api.revise(order_id, {"m1": 1}).status_code == 404


def test_revise_malformed_body_is_400(api, consumer, restaurant):
    order_id = api.approved_order(consumer, restaurant)
    r = api.post("gateway", f"/orders/{order_id}/revise", content=b"{", headers={"Content-Type": "application/json"})
    assert r.status_code == 400


def test_cancel_after_revise(api, consumer, restaurant):
    order_id = api.approved_order(consumer, restaurant)
    api.ok(api.revise(order_id, {"m1": 2}))
    poll(lambda: api.ok(api.revise(order_id, {"m1": 2}))["orderTotal"], lambda t: t == "24.68", what="revised total")

    # A cancel is refused while a revision is still in progress, so send it until it takes.
    def cancel_and_read():
        api.ok(api.cancel(order_id))
        return api.order_state(order_id)

    poll(cancel_and_read, lambda s: s == "CANCELLED", what="cancel after revise")
