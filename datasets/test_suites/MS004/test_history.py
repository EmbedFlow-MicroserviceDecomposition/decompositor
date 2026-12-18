import pytest

from conftest import UNKNOWN_ID, unique


def test_history_of_consumer_without_orders_is_empty(api, consumer):
    assert api.history(consumer) == {"orders": [], "startKey": None}


def test_history_of_unknown_consumer_is_empty(api):
    assert api.history(unique("nobody")) == {"orders": [], "startKey": None}


def test_history_without_consumer_id_is_400(api):
    assert api.get("gateway", "/orders").status_code == 400


def test_history_lists_orders_newest_first(api, consumer):
    name = unique("Hist")
    rid = api.new_restaurant(name)
    first = api.approved_order(consumer, rid)
    api.wait_history(consumer, {str(first): "APPROVED"})
    second = api.approved_order(consumer, rid)
    api.wait_history(consumer, {str(first): "APPROVED", str(second): "APPROVED"})
    assert api.history(consumer)["orders"] == [
        {"orderId": str(o), "status": "APPROVED", "restaurantId": rid, "restaurantName": name}
        for o in (second, first)]


def test_history_is_per_consumer(api, restaurant):
    a, b = api.new_consumer(), api.new_consumer()
    oa, ob = api.approved_order(a, restaurant), api.approved_order(b, restaurant)
    api.wait_history(a, {str(oa): "APPROVED"})
    api.wait_history(b, {str(ob): "APPROVED"})


def test_history_shows_cancelled(api, consumer, restaurant):
    order_id = api.approved_order(consumer, restaurant)
    api.ok(api.cancel(order_id))
    api.wait_history(consumer, {str(order_id): "CANCELLED"})


def test_history_shows_rejected(api, restaurant):
    bad = UNKNOWN_ID + int(unique("")[:8], 16)
    order_id = api.create_order(bad, restaurant)
    api.wait_state(order_id, "REJECTED")
    api.wait_history(bad, {str(order_id): "REJECTED"})


@pytest.mark.split_view
def test_get_one_order_from_history(api, consumer):
    name = unique("One")
    rid = api.new_restaurant(name)
    order_id = api.approved_order(consumer, rid)
    api.wait_history(consumer, {str(order_id): "APPROVED"})
    assert api.ok(api.get("history", f"/orders/{order_id}")) == {
        "orderId": str(order_id), "status": "APPROVED", "restaurantId": rid, "restaurantName": name}


@pytest.mark.split_view
@pytest.mark.parametrize("order_id", [str(UNKNOWN_ID), "not-a-number"])
def test_unknown_order_in_history_is_404(api, order_id):
    assert api.get("history", f"/orders/{order_id}").status_code == 404
