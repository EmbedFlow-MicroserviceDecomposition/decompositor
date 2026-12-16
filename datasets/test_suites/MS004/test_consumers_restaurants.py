import pytest

from conftest import MENU, UNKNOWN_ID, address, poll, unique


# consumers

def test_create_consumer_returns_new_id(api):
    a = api.new_consumer()
    b = api.new_consumer()
    assert isinstance(a, int) and isinstance(b, int)
    assert a != b


def test_create_consumer_through_gateway(api):
    body = {"name": {"firstName": "Ada", "lastName": unique()}}
    cid = api.ok(api.post("gateway", "/consumers", json=body))["consumerId"]
    assert api.ok(api.get("consumer", f"/consumers/{cid}"))["name"] == body["name"]


@pytest.mark.parametrize("first,last", [
    ("Ada", "Lovelace"), ("Zoë", "Ünal-Ōkubo"), ("x" * 255, "y"), ("", ""),
])
def test_get_consumer_returns_name(api, first, last):
    cid = api.ok(api.post("consumer", "/consumers", json={"name": {"firstName": first, "lastName": last}}))["consumerId"]
    assert api.ok(api.get("consumer", f"/consumers/{cid}"))["name"] == {"firstName": first, "lastName": last}


@pytest.mark.quirk
def test_get_consumer_reports_consumer_id_zero(api, consumer):
    assert api.ok(api.get("consumer", f"/consumers/{consumer}"))["consumerId"] == 0


@pytest.mark.parametrize("cid", [UNKNOWN_ID, 0, -1])
def test_get_unknown_consumer_is_404(api, cid):
    assert api.get("consumer", f"/consumers/{cid}").status_code == 404


def test_get_consumer_non_numeric_id_is_400(api):
    assert api.get("consumer", "/consumers/abc").status_code == 400


@pytest.mark.parametrize("content", [b"{not json", b""])
def test_create_consumer_unreadable_body_is_400(api, content):
    r = api.post("consumer", "/consumers", content=content, headers={"Content-Type": "application/json"})
    assert r.status_code == 400


def test_create_consumer_wrong_media_type_is_415(api):
    r = api.post("consumer", "/consumers", content=b"name=x", headers={"Content-Type": "text/plain"})
    assert r.status_code == 415


# accounting

def test_new_consumer_has_account(api, consumer):
    r = poll(lambda: api.get("accounting", f"/accounts/{consumer}"), lambda r: r.status_code == 200)
    assert r.json() == {"accountId": str(consumer)}


@pytest.mark.quirk
@pytest.mark.parametrize("account", [str(UNKNOWN_ID), "no-such-account"])
def test_get_account_echoes_any_id(api, account):
    assert api.ok(api.get("accounting", f"/accounts/{account}")) == {"accountId": account}


# restaurants

def test_create_and_get_restaurant(api):
    body = api.restaurant_body()
    rid = api.ok(api.post("restaurant", "/restaurants", json=body))["id"]
    assert isinstance(rid, int)
    assert api.ok(api.get("restaurant", f"/restaurants/{rid}")) == {"id": rid, "name": body["name"]}


def test_two_restaurants_with_same_name_get_distinct_ids(api):
    name = unique("Same")
    assert api.new_restaurant(name) != api.new_restaurant(name)


@pytest.mark.parametrize("menu", [[], [("only", "Solo", "0.00")]])
def test_create_restaurant_menu_boundaries(api, menu):
    r = api.post("restaurant", "/restaurants", json=api.restaurant_body(menu=menu))
    assert api.ok(r)["id"]


@pytest.mark.split_view
@pytest.mark.parametrize("service", ["order", "kitchen"])
def test_restaurant_is_replicated(api, restaurant, service):
    assert api.ok(api.get(service, f"/restaurants/{restaurant}")) == {"restaurantId": restaurant}


@pytest.mark.parametrize("service", ["restaurant", "order", "kitchen"])
@pytest.mark.parametrize("rid", [UNKNOWN_ID, -1])
def test_get_unknown_restaurant_is_404(api, service, rid):
    assert api.get(service, f"/restaurants/{rid}").status_code == 404


def test_get_restaurant_non_numeric_id_is_400(api):
    assert api.get("restaurant", "/restaurants/abc").status_code == 400


def test_create_restaurant_malformed_body_is_400(api):
    r = api.post("restaurant", "/restaurants", content=b"{", headers={"Content-Type": "application/json"})
    assert r.status_code == 400


@pytest.mark.quirk
def test_create_restaurant_with_non_numeric_price_is_500(api):
    body = api.restaurant_body(menu=[("m1", "Bad", "abc")])
    assert api.post("restaurant", "/restaurants", json=body).status_code == 500
