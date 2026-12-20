import pytest

from conftest import UNKNOWN_ID, later, poll, stays, unused_courier


@pytest.fixture
def courier(api):
    """Make sure at least one courier is available; accepting a ticket needs one."""
    cid = unused_courier()
    assert api.set_courier(cid, True).status_code == 200
    return cid


@pytest.fixture
def order(api, consumer, restaurant):
    order_id = api.approved_order(consumer, restaurant)
    api.wait_delivery(order_id, "PENDING")
    return order_id


# couriers

@pytest.mark.parametrize("available", [True, False])
def test_set_courier_availability(api, courier, available):
    r = api.set_courier(unused_courier(), available)
    assert r.status_code == 200 and r.content == b""


def test_courier_availability_can_be_toggled(api):
    cid = unused_courier()
    for available in (True, False, False, True):
        assert api.set_courier(cid, available).status_code == 200


def test_courier_non_numeric_id_is_400(api):
    assert api.post("delivery", "/couriers/abc/availability", json={"available": True}).status_code == 400


def test_courier_malformed_body_is_400(api):
    r = api.post("delivery", f"/couriers/{unused_courier()}/availability", content=b"{",
                 headers={"Content-Type": "application/json"})
    assert r.status_code == 400


# delivery view

def test_new_order_has_pending_delivery(api, order):
    assert api.ok(api.delivery(order)) == {
        "deliveryInfo": {"id": order, "state": "PENDING"}, "assignedCourier": None, "courierActions": []}


@pytest.mark.parametrize("delivery_id", [UNKNOWN_ID, -1])
def test_unknown_delivery_is_404(api, delivery_id):
    assert api.delivery(delivery_id).status_code == 404


def test_delivery_non_numeric_id_is_400(api):
    assert api.get("delivery", "/deliveries/abc").status_code == 400


# ticket accept

def test_accept_schedules_delivery(api, courier, order):
    r = api.accept(order)
    assert r.status_code == 200 and r.content == b""
    status = api.wait_delivery(order, "SCHEDULED")
    assert status["assignedCourier"] is not None
    assert status["courierActions"] == [{"type": "PICKUP"}, {"type": "DROPOFF"}]


@pytest.mark.quirk
def test_ticket_can_be_accepted_twice(api, courier, order):
    """accept() never moves the ticket to ACCEPTED, so it stays acceptable."""
    assert api.accept(order).status_code == 200
    api.wait_delivery(order, "SCHEDULED")
    assert api.accept(order).status_code == 200


@pytest.mark.quirk
def test_accept_with_past_ready_by_is_500(api, courier, order):
    assert api.accept(order, later(-48)).status_code == 500
    stays(lambda: api.ok(api.delivery(order))["deliveryInfo"]["state"], "PENDING")


@pytest.mark.quirk
def test_accept_without_ready_by_is_500(api, order):
    assert api.post("kitchen", f"/tickets/{order}/accept", json={}).status_code == 500


def test_accept_with_unparseable_ready_by_is_400(api, order):
    assert api.accept(order, "soon").status_code == 400


@pytest.mark.quirk
def test_accept_unknown_ticket_is_500(api):
    assert api.accept(UNKNOWN_ID).status_code == 500


def test_accept_non_numeric_id_is_400(api):
    assert api.post("kitchen", "/tickets/abc/accept", json={"readyBy": later()}).status_code == 400


# cancel and revise against ticket and delivery

def test_cancel_cancels_delivery(api, order):
    api.ok(api.cancel(order))
    api.wait_state(order, "CANCELLED")
    status = api.wait_delivery(order, "CANCELLED")
    assert status["assignedCourier"] is None


def test_cancel_after_accept_unassigns_courier(api, courier, order):
    assert api.accept(order).status_code == 200
    api.wait_delivery(order, "SCHEDULED")
    api.ok(api.cancel(order))
    api.wait_state(order, "CANCELLED")
    status = api.wait_delivery(order, "CANCELLED")
    assert status["assignedCourier"] is None and status["courierActions"] == []


@pytest.mark.quirk
def test_accept_after_cancel_is_500(api, order):
    api.ok(api.cancel(order))
    api.wait_state(order, "CANCELLED")
    api.wait_delivery(order, "CANCELLED")
    assert api.accept(order).status_code == 500


def test_accept_after_revise(api, courier, order):
    api.ok(api.revise(order, {"m1": 2}))
    poll(lambda: api.ok(api.revise(order, {"m1": 2}))["orderTotal"], lambda t: t == "24.68", what="revised total")
    api.wait_state(order, "APPROVED")
    poll(lambda: api.accept(order).status_code, lambda s: s == 200, what="ticket acceptable")
    api.wait_delivery(order, "SCHEDULED")


@pytest.mark.quirk
def test_rejected_order_ticket_cannot_be_accepted(api, courier, restaurant):
    order_id = api.create_order(UNKNOWN_ID, restaurant)
    api.wait_state(order_id, "REJECTED")
    assert api.accept(order_id).status_code == 500
