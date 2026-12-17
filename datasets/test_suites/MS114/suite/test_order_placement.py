"""Checkouts and order placement.

At this revision a checkout or an order can never be stored: every well-formed request fails
with a server error for customers and administrators alike, and leaves no trace. The tests pin
that observable behaviour (marked quirk) and the request validation that runs before it.
"""
import pytest

from conftest import quietly, unique
from purchase_support import DATE_RANGE, UNKNOWN_ID, brand, cart, order_body, product  # noqa: F401

CHECKOUTS = "/order/storefront/checkouts"
ORDERS = "/order/storefront/orders"


def _backoffice_orders_for(admin, email):
    r = admin.get("/order/backoffice/orders", params={**DATE_RANGE, "email": email})
    assert r.status_code == 200
    return r.json()


def test_anonymous_cannot_create_checkout(anonymous, product):
    r = anonymous.post(CHECKOUTS, json={"email": "a@example.com",
                                        "checkoutItemPostVms": [{"productId": product["id"], "quantity": 1}]})
    assert r.status_code == 403


@pytest.mark.parametrize("items", [[], None])
def test_checkout_requires_items(customer, items):
    body = {"email": customer.profile["email"]}
    if items is not None:
        body["checkoutItemPostVms"] = items
    assert customer.post(CHECKOUTS, json=body).status_code == 400


@pytest.mark.quirk
def test_customer_checkout_fails_and_keeps_cart(customer, product):
    customer.post("/cart/storefront/cart/items", json={"productId": product["id"], "quantity": 2})
    r = customer.post(CHECKOUTS, json={"email": customer.profile["email"], "note": "n",
                                       "checkoutItemPostVms": [{"productId": product["id"], "quantity": 2}]})
    assert r.status_code == 500
    assert quietly(lambda: cart(customer)) == {product["id"]: 2}


@pytest.mark.quirk
def test_admin_checkout_fails_too(admin, product):
    r = admin.post(CHECKOUTS, json={"email": "admin@example.com",
                                    "checkoutItemPostVms": [{"productId": product["id"], "quantity": 1}]})
    assert r.status_code == 500


@pytest.mark.quirk
def test_checkout_of_unknown_product_is_server_error(customer):
    r = customer.post(CHECKOUTS, json={"email": customer.profile["email"],
                                       "checkoutItemPostVms": [{"productId": UNKNOWN_ID, "quantity": 1}]})
    assert r.status_code == 500


@pytest.mark.quirk
@pytest.mark.parametrize("method,path,body", [
    ("GET", f"{CHECKOUTS}/{{key}}", None),
    ("PUT", f"{CHECKOUTS}/status", {"checkoutId": "{key}", "checkoutStatus": "COMPLETED"}),
    ("PUT", f"{CHECKOUTS}/{{key}}/payment-method", {"paymentMethodId": "COD"}),
    ("GET", f"{ORDERS}/checkout/{{key}}", None),
])
def test_unknown_checkout_is_server_error(customer, method, path, body):
    key = unique("nochk")
    path = path.replace("{key}", key)
    if body is not None:
        body = {k: (v.replace("{key}", key) if isinstance(v, str) else v) for k, v in body.items()}
        r = customer.request(method, path, json=body)
    else:
        r = customer.request(method, path)
    assert r.status_code == 500


@pytest.mark.parametrize("field", ["email", "checkoutId", "shippingAddressPostVm", "billingAddressPostVm",
                                   "deliveryMethod", "paymentMethod", "paymentStatus", "totalPrice",
                                   "orderItemPostVms"])
def test_order_requires_field(customer, product, field):
    body = order_body(product["id"], 1, 12.5, customer.profile["email"])
    del body[field]
    assert customer.post(ORDERS, json=body).status_code == 400


def test_order_rejects_unknown_delivery_method(customer, product):
    body = order_body(product["id"], 1, 12.5, customer.profile["email"])
    body["deliveryMethod"] = "TELEPORT"
    assert customer.post(ORDERS, json=body).status_code == 400


@pytest.mark.quirk
def test_customer_order_fails_and_leaves_no_trace(admin, customer, product):
    customer.post("/cart/storefront/cart/items", json={"productId": product["id"], "quantity": 2})
    email = customer.profile["email"]
    r = customer.post(ORDERS, json=order_body(product["id"], 2, 12.5, email))
    assert r.status_code == 500
    assert quietly(lambda: cart(customer)) == {product["id"]: 2}
    assert customer.ok("/order/storefront/orders/my-orders", params={"productName": ""}) == []
    listing = _backoffice_orders_for(admin, email)
    assert listing["totalElements"] == 0


@pytest.mark.quirk
def test_admin_order_fails_and_leaves_no_trace(admin, product):
    email = f"{unique('buyer')}@example.com"
    r = admin.post(ORDERS, json=order_body(product["id"], 1, 12.5, email))
    assert r.status_code == 500
    listing = _backoffice_orders_for(admin, email)
    assert listing["totalElements"] == 0
    assert listing["orderList"] is None


@pytest.mark.quirk
def test_order_with_blank_address_field_is_server_error(customer, product):
    body = order_body(product["id"], 1, 12.5, customer.profile["email"])
    body["shippingAddressPostVm"]["city"] = ""
    assert customer.post(ORDERS, json=body).status_code == 500


@pytest.mark.quirk
def test_failed_order_does_not_change_product(admin, customer, product):
    before = admin.ok(f"/product/backoffice/products/{product['id']}")
    customer.post(ORDERS, json=order_body(product["id"], 3, 12.5, customer.profile["email"]))
    after = quietly(lambda: admin.ok(f"/product/backoffice/products/{product['id']}"))
    assert after == before
