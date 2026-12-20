import re

import pytest

from conftest import text

NAMES = ["Black Tea", "Green Tea", "Herbal Tea", "Rooibos", "White Tea"]


def test_home_lists_categories(shop):
    page = shop.get("/")
    assert page.status == 200
    assert page.title == "TeaStore Home"
    assert [n for _, n in page.categories()] == NAMES
    assert not page.signed_in


@pytest.mark.parametrize("path,title", [("/login", "TeaStore Login"), ("/about", "TeaStore About Us"),
                                        ("/database", "TeaStore Database"), ("/status", "TeaStore Status"),
                                        ("/cart", "TeaStore Cart")])
def test_static_pages(shop, path, title):
    page = shop.get(path)
    assert (page.status, page.title) == (200, title)


def test_ready_endpoint(shop):
    r = shop.client.get("/rest/ready/isready")
    assert (r.status_code, r.text) == (200, "true")


@pytest.mark.parametrize("index", range(5))
def test_category_first_page(shop, catalogue, index):
    cid, name = catalogue["categories"][index]
    page = shop.get(f"/category?category={cid}&page=1")
    assert page.status == 200
    assert page.title == f"TeaStore Categorie {name}"
    assert page.headings()[0] == name
    products = page.listed()
    assert len(products) == 20
    assert len({p["id"] for p in products}) == 20
    assert all(p["price"] > 0 for p in products)
    assert page.pages() == ["2", "3", "4", "5", "next"]


def test_second_page_differs(shop, catalogue):
    cid = catalogue["categories"][0][0]
    page = shop.get(f"/category?category={cid}&page=2")
    assert len(page.listed()) == 20
    assert not {p["id"] for p in page.listed()} & {p["id"] for p in catalogue["products"]}
    assert page.pages()[0] == "previous"


def test_last_page(shop, catalogue):
    page = shop.get(f"/category?category={catalogue['categories'][0][0]}&page=5")
    assert len(page.listed()) == 20
    assert page.pages()[0] == "previous" and "next" not in page.pages()


@pytest.mark.quirk
def test_page_past_end_shows_first_page(shop, catalogue):
    page = shop.get(f"/category?category={catalogue['categories'][0][0]}&page=99")
    assert page.listed() == catalogue["products"]


@pytest.mark.parametrize("size", [5, 10, 30, 50])
def test_page_size_is_remembered(shop, catalogue, size):
    cid = catalogue["categories"][0][0]
    r = shop.post("/category", {"number": str(size), "page": "1", "category": str(cid)})
    assert r.status == 302
    assert r.location == f"/category?category={cid}&page=1"
    assert len(shop.get(r.location).listed()) == size


@pytest.mark.parametrize("path", ["/category", "/product", "/nope", "/order", "/profile", "/error",
                                  "/loginAction", "/dataBaseAction"])
def test_redirects_home(shop, path):
    r = shop.get(path)
    assert (r.status, r.location) == (302, "/")


@pytest.mark.parametrize("path", ["/category?category=999999", "/product?id=999999"])
def test_unknown_record(shop, path):
    page = shop.get(path)
    assert page.status == 404
    assert "404: Not Found Exception" in text(page.html)


@pytest.mark.quirk
@pytest.mark.parametrize("path", ["/category?category=abc", "/product?id=abc", "/category?category=2&page=x"])
def test_non_numeric_parameter_is_server_error(shop, path):
    page = shop.get(path)
    assert page.status == 500
    assert "500: Internal Exception" in text(page.html)


def test_product_page(shop, catalogue):
    product = catalogue["products"][0]
    page = shop.get(f"/product?id={product['id']}")
    assert (page.status, page.title) == (200, "TeaStore Product")
    assert page.headings()[0] == product["name"]
    assert f"Price: $ {product['price']:.2f}" in text(page.html)
    assert f'name="productid" value="{product["id"]}"' in page.html


def test_product_page_recommends_three_others(shop, catalogue):
    pid = catalogue["products"][0]["id"]
    page = shop.get(f"/product?id={pid}")
    ads = page.html.split("Are you interested in?", 1)[1]
    ids = set(re.findall(r'name="productid" value="(\d+)"', ads))
    assert len(ids) == 3 and str(pid) not in ids
