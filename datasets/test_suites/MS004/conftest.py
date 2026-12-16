import os
import time
import uuid
from datetime import datetime, timedelta, timezone

import httpx
import pytest

_PORTS = {
    "gateway": 21000,
    "consumer": 21001,
    "restaurant": 21002,
    "order": 21003,
    "kitchen": 21004,
    "accounting": 21005,
    "delivery": 21006,
    "history": 21007,
}
_VARS = {
    "gateway": "GATEWAY_BASE_URL",
    "consumer": "CONSUMER_BASE_URL",
    "restaurant": "RESTAURANT_BASE_URL",
    "order": "ORDER_BASE_URL",
    "kitchen": "KITCHEN_BASE_URL",
    "accounting": "ACCOUNTING_BASE_URL",
    "delivery": "DELIVERY_BASE_URL",
    "history": "ORDER_HISTORY_BASE_URL",
}
_BASE = os.environ.get("BASE_URL")


def _url(name):
    default = _BASE or f"http://127.0.0.1:{_PORTS[name]}"
    return os.environ.get(_VARS[name], default).rstrip("/")


URLS = {name: _url(name) for name in _PORTS}
READY_TIMEOUT = float(os.environ.get("READY_TIMEOUT", "600"))
ASYNC_TIMEOUT = float(os.environ.get("ASYNC_TIMEOUT", "60"))
# How long a state must stay unchanged to count as "nothing happens".
SETTLE = float(os.environ.get("SETTLE_SECONDS", "8"))
UNKNOWN_ID = 987654321012

MENU = [("m1", "Chicken Vindaloo", "12.34"), ("m2", "Garlic Naan", "3.50")]
PRICES = {item_id: price for item_id, _, price in MENU}


def unique(prefix="t"):
    return f"{prefix}{uuid.uuid4().hex[:12]}"


def unused_courier():
    return 10**12 + uuid.uuid4().int % 10**12


def address(**kw):
    a = {"street1": "1 Main Street", "street2": "Unit 2", "city": "Oakland", "state": "CA", "zip": "94611"}
    a.update(kw)
    return a


def later(hours=48):
    """A local date-time without zone. Use offsets of more than a day so server time zones cannot matter."""
    now = datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0)
    return (now + timedelta(hours=hours)).isoformat()


def poll(fetch, accept, timeout=None, what="condition"):
    """Call fetch() until accept(value) is true; return the value."""
    deadline = time.time() + (timeout or ASYNC_TIMEOUT)
    while True:
        value = fetch()
        if accept(value):
            return value
        if time.time() > deadline:
            shown = f"{value.status_code} {value.text[:300]}" if isinstance(value, httpx.Response) else value
            raise AssertionError(f"timed out waiting for {what}; last: {shown}")
        time.sleep(0.5)


def stays(fetch, expected, seconds=None):
    """Assert fetch() keeps returning expected for a settle window."""
    deadline = time.time() + (seconds or SETTLE)
    while time.time() < deadline:
        assert fetch() == expected
        time.sleep(0.5)


class Api:
    def __init__(self, client):
        self.client = client

    def request(self, service, method, path, **kw):
        return self.client.request(method, URLS[service] + path, **kw)

    def get(self, service, path, **kw):
        return self.request(service, "GET", path, **kw)

    def post(self, service, path, **kw):
        return self.request(service, "POST", path, **kw)

    def ok(self, response):
        assert response.status_code == 200, (
            f"{response.request.method} {response.request.url}: {response.status_code} {response.text[:300]}")
        return response.json()

    # consumers
    def new_consumer(self, first=None, last=None):
        body = {"name": {"firstName": first or unique("First"), "lastName": last or unique("Last")}}
        return self.ok(self.post("consumer", "/consumers", json=body))["consumerId"]

    # restaurants
    def restaurant_body(self, name=None, menu=MENU):
        return {
            "name": name or unique("Rest"),
            "address": address(street1="500 Pickup Road"),
            "menu": {"menuItems": [{"id": i, "name": n, "price": p} for i, n, p in menu]},
        }

    def new_restaurant(self, name=None, menu=MENU):
        rid = self.ok(self.post("restaurant", "/restaurants", json=self.restaurant_body(name, menu)))["id"]
        self.wait_restaurant(rid)
        return rid

    def wait_restaurant(self, rid):
        """Wait until the order and kitchen sides have received the restaurant."""
        for service in ("order", "kitchen"):
            poll(lambda: self.get(service, f"/restaurants/{rid}"), lambda r: r.status_code == 200,
                 what=f"restaurant {rid} at {service}")

    # orders
    def order_body(self, consumer_id, restaurant_id, items=(("m1", 1),), **kw):
        body = {
            "consumerId": consumer_id,
            "restaurantId": restaurant_id,
            "deliveryTime": later(72),
            "deliveryAddress": address(),
            "lineItems": [{"menuItemId": i, "quantity": q} for i, q in items],
        }
        body.update(kw)
        return body

    def create_order(self, consumer_id, restaurant_id, items=(("m1", 1),)):
        r = self.post("gateway", "/orders", json=self.order_body(consumer_id, restaurant_id, items))
        return self.ok(r)["orderId"]

    def order_state(self, order_id):
        r = self.get("gateway", f"/orders/{order_id}")
        if r.status_code != 200:
            return r.status_code
        return r.json()["orderInfo"]["state"]

    def wait_state(self, order_id, state):
        poll(lambda: self.order_state(order_id), lambda s: s == state, what=f"order {order_id} {state}")

    def approved_order(self, consumer_id, restaurant_id, items=(("m1", 1),)):
        order_id = self.create_order(consumer_id, restaurant_id, items)
        self.wait_state(order_id, "APPROVED")
        return order_id

    def cancel(self, order_id):
        return self.post("gateway", f"/orders/{order_id}/cancel")

    def revise(self, order_id, quantities):
        body = {"revisedOrderLineItems": [{"menuItemId": i, "quantity": q} for i, q in quantities.items()]}
        return self.post("gateway", f"/orders/{order_id}/revise", json=body)

    def wait_total(self, order_id, total):
        poll(lambda: self.get("order", f"/orders/{order_id}"),
             lambda r: r.status_code == 200 and r.json()["orderTotal"] == total and r.json()["state"] == "APPROVED",
             what=f"order {order_id} total {total}")

    # kitchen / delivery
    def accept(self, ticket_id, ready_by=None):
        return self.post("kitchen", f"/tickets/{ticket_id}/accept", json={"readyBy": ready_by or later()})

    def set_courier(self, courier_id, available):
        return self.post("delivery", f"/couriers/{courier_id}/availability", json={"available": available})

    def delivery(self, order_id):
        return self.get("delivery", f"/deliveries/{order_id}")

    def wait_delivery(self, order_id, state):
        r = poll(lambda: self.delivery(order_id),
                 lambda r: r.status_code == 200 and r.json()["deliveryInfo"]["state"] == state,
                 what=f"delivery {order_id} {state}")
        return r.json()

    # history
    def history(self, consumer_id):
        return self.ok(self.get("gateway", "/orders", params={"consumerId": consumer_id}))

    def wait_history(self, consumer_id, expected):
        """expected: {orderId(str): status}"""
        return poll(lambda: {o["orderId"]: o["status"] for o in self.history(consumer_id)["orders"]},
                    lambda got: got == expected, what=f"history of consumer {consumer_id} = {expected}")


@pytest.fixture(scope="session")
def client():
    with httpx.Client(timeout=30) as c:
        api = Api(c)
        deadline = time.time() + READY_TIMEOUT
        while True:
            # A whole create-order saga plus delivery and history must work before testing starts.
            try:
                assert api.set_courier(unused_courier(), True).status_code == 200
                cid = api.new_consumer()
                rid = api.new_restaurant()
                oid = api.approved_order(cid, rid)
                api.wait_delivery(oid, "PENDING")
                api.wait_history(cid, {str(oid): "APPROVED"})
                break
            except (httpx.HTTPError, AssertionError, KeyError, ValueError) as e:
                if time.time() > deadline:
                    pytest.exit(f"system not ready: {e!r}", returncode=2)
                time.sleep(3)
        yield c


@pytest.fixture
def api(client):
    return Api(client)


@pytest.fixture(scope="session")
def restaurant(client):
    return Api(client).new_restaurant()


@pytest.fixture
def consumer(api):
    return api.new_consumer()
