import pytest

from conftest import PRICES, unique

STOCK = {"329299": (35, "Raleigh"), "329199": (12, "Raleigh"), "165613": (45, "Raleigh"),
         "165954": (87, "Raleigh"), "444434": (43, "Raleigh"), "444435": (32, "Raleigh"), "444436": (53, "Tokyo")}


def test_catalogue(api):
    products = api.products()
    assert {i: p["price"] for i, p in products.items()} == PRICES
    assert products["329299"]["name"] == "Red Fedora"
    assert products["444436"]["name"] == "Lytro Camera"
    assert all(p["desc"] for p in products.values())


def test_trailing_slash(api):
    assert api.json("GET", "/products/") == api.json("GET", "/products")


@pytest.mark.parametrize("item", sorted(STOCK))
def test_availability(api, item):
    a = api.products()[item]["availability"]
    assert (a["itemId"], a["quantity"], a["location"]) == (item, *STOCK[item])
    assert a["link"] == f"http://maps.google.com/?q={STOCK[item][1]}"


def test_item_without_stock_record(api):
    assert api.products()["165614"]["availability"]["quantity"] == 0


def test_every_product_has_a_rating(api):
    for p in api.products().values():
        assert p["rating"]["count"] >= 1 and p["rating"]["rating"] > 0


def test_new_rating(api):
    item = unique("item")
    assert api.rate(item, 4) == {"itemId": item, "rating": 4.0, "count": 1}


def test_ratings_are_averaged(api):
    item = unique("item")
    api.rate(item, 4)
    assert api.rate(item, 2) == {"itemId": item, "rating": 3.0, "count": 2}
    assert api.rate(item, 5) == {"itemId": item, "rating": pytest.approx(11 / 3), "count": 3}


@pytest.mark.quirk
def test_rating_is_not_range_checked(api):
    item = unique("item")
    assert api.rate(item, 9)["rating"] == 9.0


@pytest.mark.quirk
def test_non_numeric_rating_returns_empty_rating(api):
    r = api.request("POST", f"/rating/{unique('item')}/abc")
    assert r.status_code == 200
    assert r.json() == {"itemId": None, "rating": 0.0, "count": 0}


def test_reviews(api):
    reviews = api.json("GET", "/review/329299")
    assert [(r["reviewId"], r["username"], r["rating"], r["title"]) for r in reviews] == [
        (1, "James Falkner", 5, "Best hate EVAR"), (2, "Vijay Singh", 2, "Meh.. I've seen better")]
    assert reviews[0]["content"] == "This is the best hat I've ever worn!!"
    assert reviews[0]["itemId"] == "329299"
    assert reviews[0]["createDate"] == 1449273600000


@pytest.mark.parametrize("item,user", [("165613", "Susan Ellington"), ("444435", "Tony Stark")])
def test_single_review(api, item, user):
    assert [r["username"] for r in api.json("GET", f"/review/{item}")] == [user]


def test_no_reviews(api):
    assert api.json("GET", "/review/000000") == []


@pytest.mark.parametrize("method,path", [("GET", "/cart/"), ("GET", "/nope"), ("PUT", "/products"),
                                         ("GET", "/rating/329299")])
def test_unknown_route(api, method, path):
    r = api.request(method, path)
    assert r.status_code == 404
    body = r.json()
    assert (body["status"], body["error"], body["path"]) == (404, "Not Found", "/api" + path)


def test_cors_headers(api):
    r = api.request("GET", "/products", headers={"Origin": "http://shop.example"})
    assert r.headers["access-control-allow-origin"] == "http://shop.example"
    assert r.headers["access-control-allow-credentials"] == "true"


def test_preflight(api):
    r = api.request("OPTIONS", "/cart/abc")
    assert r.status_code == 200
    assert "DELETE" in r.headers["access-control-allow-methods"]
