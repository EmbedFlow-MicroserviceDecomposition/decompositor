import os
import time
import uuid

import httpx
import pytest

BASE_URL = os.environ.get("BASE_URL", "http://127.0.0.1:22080").rstrip("/")
READY_TIMEOUT = float(os.environ.get("READY_TIMEOUT", "600"))

PRICES = {"329299": 34.99, "329199": 8.50, "165613": 17.80, "165614": 28.75,
          "165954": 6.00, "444434": 24.00, "444435": 106.00, "444436": 44.30}
PROMO = {"329299": 0.25}


def unique(prefix="t"):
    return f"{prefix}{uuid.uuid4().hex[:12]}"


def shipping(items_total):
    """Shipping charge before the free-shipping promotion."""
    for limit, charge in ((25, 2.99), (50, 4.99), (75, 6.99), (100, 8.99), (10000, 10.99)):
        if 0 <= items_total < limit:
            return charge
    return 0.0


class Api:
    def __init__(self, client):
        self.client = client

    def request(self, method, path, **kw):
        return self.client.request(method, BASE_URL + "/api" + path, **kw)

    def json(self, method, path, status=200, **kw):
        r = self.request(method, path, **kw)
        assert r.status_code == status, f"{method} {path}: {r.status_code}"
        return r.json()

    def products(self):
        return {p["itemId"]: p for p in self.json("GET", "/products")}

    def cart(self, cart_id):
        return self.json("GET", f"/cart/{cart_id}")

    def add(self, cart_id, item, quantity=1):
        return self.json("POST", f"/cart/{cart_id}/{item}/{quantity}")

    def remove(self, cart_id, item, quantity=1):
        return self.json("DELETE", f"/cart/{cart_id}/{item}/{quantity}")

    def rate(self, item, rating):
        return self.json("POST", f"/rating/{item}/{rating}", status=201)


def lines(cart):
    return {i["product"]["itemId"]: i["quantity"] for i in cart["shoppingCartItemList"]}


def assert_totals(cart, quantities):
    """The money fields of a cart that holds the given quantities."""
    items = sum(PRICES[i] * (1 - PROMO.get(i, 0)) * q for i, q in quantities.items())
    savings = -sum(PRICES[i] * PROMO.get(i, 0) * q for i, q in quantities.items())
    charge = shipping(items) if quantities else 0.0
    free = items >= 75
    assert cart["cartItemTotal"] == pytest.approx(items)
    assert cart["cartItemPromoSavings"] == pytest.approx(savings)
    assert cart["shippingTotal"] == pytest.approx(0.0 if free else charge)
    assert cart["shippingPromoSavings"] == pytest.approx(-charge if free else 0.0)
    assert cart["cartTotal"] == pytest.approx(items + (0.0 if free else charge))


@pytest.fixture(scope="session")
def client():
    with httpx.Client(timeout=30) as c:
        api = Api(c)
        deadline = time.time() + READY_TIMEOUT
        while True:
            try:
                products = api.products()
                review = api.json("GET", "/review/329299")
                cart = api.add(unique("ready"), "329299")
                rating = api.rate(unique("ready"), 1)
                # Every backend must answer for itself, not through a gateway fallback.
                if (len(products) == 8 and products["329299"]["availability"]["quantity"] == 35
                        and len(review) == 2 and lines(cart) and rating["count"] == 1):
                    break
                state = "fallback data"
            except (httpx.HTTPError, AssertionError, KeyError, ValueError) as e:
                state = repr(e)
            if time.time() > deadline:
                pytest.exit(f"system not ready: {state}", returncode=2)
            time.sleep(3)
        yield c


@pytest.fixture
def api(client):
    return Api(client)


@pytest.fixture
def cart_id():
    return unique("cart")


def pytest_collection_modifyitems(config, items):
    if os.environ.get("REVERSE_ORDER") == "1":
        items.reverse()
