"""Payment providers and the payment init/capture/cancel endpoints (PayPal itself is never called)."""
import pytest

from conftest import unique

PROVIDERS = "/payment/storefront/payment-providers"
ADMIN_PROVIDERS = "/payment/backoffice/payment-providers"


def _listed(client):
    r = client.get(PROVIDERS, params={"size": 100})
    assert r.status_code == 200
    return {p["id"]: p for p in r.json()}


def _provider_body(**fields):
    s = unique("pay")
    body = {"id": s, "enabled": False, "name": f"Provider {s}", "configureUrl": f"{s}-config",
            "landingViewComponentName": "landing", "additionalSettings": ""}
    body.update(fields)
    return body


@pytest.mark.parametrize("who", ["anonymous", "customer"])
def test_storefront_lists_cod_and_paypal(request, who):
    providers = _listed(request.getfixturevalue(who))
    assert providers["COD"]["name"] == "Cash on Delivery"
    assert providers["COD"]["configureUrl"] == "cod-config"
    assert providers["PAYPAL"]["name"] == "paypal"
    assert providers["PAYPAL"]["configureUrl"] == "paypal-config"


def test_storefront_list_is_pageable(anonymous):
    everything = _listed(anonymous)
    r = anonymous.get(PROVIDERS, params={"page": 0, "size": 1})
    assert r.status_code == 200
    page = r.json()
    assert len(page) == 1
    assert page[0]["id"] in everything


def test_create_disabled_provider_is_hidden_from_storefront(admin, anonymous):
    body = _provider_body()
    r = admin.post(ADMIN_PROVIDERS, json=body)
    assert r.status_code == 201
    created = r.json()
    assert (created["id"], created["name"], created["configureUrl"]) == (body["id"], body["name"],
                                                                        body["configureUrl"])
    assert body["id"] not in _listed(anonymous)


def test_enabling_and_disabling_provider_controls_storefront(admin, anonymous):
    body = _provider_body()
    assert admin.post(ADMIN_PROVIDERS, json=body).status_code == 201
    try:
        r = admin.put(ADMIN_PROVIDERS, json={**body, "enabled": True, "name": "Renamed", "configureUrl": "new-url"})
        assert r.status_code == 200
        assert (r.json()["name"], r.json()["configureUrl"]) == ("Renamed", "new-url")
        shown = _listed(anonymous)
        assert shown[body["id"]]["name"] == "Renamed"
        assert shown[body["id"]]["configureUrl"] == "new-url"
    finally:
        admin.put(ADMIN_PROVIDERS, json={**body, "enabled": False})
    assert body["id"] not in _listed(anonymous)


def test_update_unknown_provider_is_not_found(admin):
    assert admin.put(ADMIN_PROVIDERS, json=_provider_body()).status_code == 404


@pytest.mark.parametrize("missing", ["id", "name", "configureUrl"])
def test_create_provider_requires_field(admin, missing):
    body = _provider_body()
    del body[missing]
    assert admin.post(ADMIN_PROVIDERS, json=body).status_code == 400


def test_create_provider_with_existing_id_is_rejected(admin):
    body = _provider_body()
    assert admin.post(ADMIN_PROVIDERS, json=body).status_code == 201
    assert admin.post(ADMIN_PROVIDERS, json={**body, "name": "again"}).status_code == 400


@pytest.mark.parametrize("method", ["POST", "PUT"])
def test_provider_admin_needs_admin(customer, anonymous, method):
    body = _provider_body()
    assert customer.request(method, ADMIN_PROVIDERS, json=body).status_code == 403
    assert anonymous.request(method, ADMIN_PROVIDERS, json=body).status_code == 401


@pytest.mark.quirk
@pytest.mark.parametrize("path,body", [
    ("/payment/init", {"paymentMethod": "COD", "totalPrice": 25, "checkoutId": "c"}),
    ("/payment/capture", {"paymentMethod": "COD", "token": "t"}),
    ("/payment/init", {"paymentMethod": "BOGUS", "totalPrice": 25, "checkoutId": "c"}),
])
def test_payment_without_handler_is_server_error(customer, path, body):
    # Only PayPal has a payment handler: cash on delivery cannot be initiated or captured.
    r = customer.post(path, json={**body, "checkoutId": unique("chk")} if "checkoutId" in body else body)
    assert r.status_code == 500


@pytest.mark.parametrize("method,path", [("POST", "/payment/init"), ("POST", "/payment/capture"),
                                         ("GET", "/payment/cancel")])
def test_payment_flow_needs_login(anonymous, method, path):
    kw = {"json": {"paymentMethod": "COD"}} if method == "POST" else {}
    assert anonymous.request(method, path, **kw).status_code == 401


def test_cancel_payment_confirms(customer):
    r = customer.get("/payment/cancel")
    assert r.status_code == 200
    assert r.text == "Payment cancelled"
