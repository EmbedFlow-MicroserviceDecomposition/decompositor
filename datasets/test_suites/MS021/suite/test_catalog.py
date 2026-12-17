import pytest

from conftest import (BLACK_TEA_FIRST, CATEGORIES, PRODUCTS_PER_CATEGORY, is_png_data_uri, query_of, set_query,
                      text)


def test_home_lists_the_categories(browser):
    home = browser.home()
    assert home.status == 200
    labels = [text(a) for a in home.select("li.category-item a")]
    assert labels == [f"{name} {description}" for name, description in CATEGORIES]


def test_home_shows_the_store_icon(browser):
    home = browser.home()
    assert any(is_png_data_uri(img.get("src", "")) for img in home.select("img"))


def test_category_page_shows_its_products(browser):
    page = browser.category("Black Tea")
    assert page.status == 200
    assert "Black Tea" in page.title
    assert [text(h) for h in page.select("h2")][:1] == ["Black Tea"]
    products = page.products()
    assert len(products) == 20
    assert [(p["name"], p["price"]) for p in products[:4]] == BLACK_TEA_FIRST
    assert products[0]["description"] == "Great Black Tea: Earl Grey (loose)"
    assert len({p["id"] for p in products}) == 20
    assert all(is_png_data_uri(p["image"]) for p in products)


@pytest.mark.parametrize("name", [c[0] for c in CATEGORIES])
def test_every_category_has_its_own_products(browser, name):
    products = browser.category(name).products()
    assert len(products) == 20
    assert all(p["description"].startswith(f"Great {name}:") for p in products)


def test_all_products_of_a_category_can_be_paged_through(browser):
    seen = []
    for page in range(1, 6):
        seen += browser.category("Green Tea", page).products()
    assert len(seen) == PRODUCTS_PER_CATEGORY
    assert len({p["id"] for p in seen}) == PRODUCTS_PER_CATEGORY


def test_categories_do_not_share_products(browser):
    black = {p["id"] for p in browser.category("Black Tea").products()}
    white = {p["id"] for p in browser.category("White Tea").products()}
    assert black.isdisjoint(white)


@pytest.mark.parametrize("page,expected", [
    (1, ["1", "2", "3", "4", "5", "next"]),
    (2, ["previous", "1", "2", "3", "4", "next"]),
    (3, ["previous", "1", "2", "3", "4", "5", "next"]),
    (5, ["previous", "1", "2", "3", "4", "5"]),
])
def test_pagination_links(browser, page, expected):
    assert browser.category("Herbal Tea", page).pagination() == expected


@pytest.mark.parametrize("page", [6, 999])
def test_page_beyond_the_last_shows_the_first(browser, page):
    first = browser.category("Rooibos", 1).products()
    beyond = browser.category("Rooibos", page)
    assert beyond.status == 200
    assert beyond.products() == first


def test_pages_do_not_overlap(browser):
    one = {p["id"] for p in browser.category("Rooibos", 1).products()}
    two = {p["id"] for p in browser.category("Rooibos", 2).products()}
    assert one.isdisjoint(two)


@pytest.mark.parametrize("number,pages", [(5, 20), (10, 10), (30, 4), (50, 2)])
def test_products_per_page_can_be_chosen(browser, number, pages):
    href = browser.home().category_links()["White Tea"]
    category = query_of(href)["category"]
    targets, page = browser.submit("category", {"number": number, "page": 1, "category": category})
    assert targets == [f"/category?category={category}&page=1"]
    assert len(page.products()) == number
    last = browser.page(set_query(href, page=pages))
    assert len(last.products()) == PRODUCTS_PER_CATEGORY - number * (pages - 1)
    # The choice is remembered for later pages.
    assert len(browser.category("Black Tea").products()) == number


def test_products_per_page_is_per_visitor(new_browser):
    a, b = new_browser(), new_browser()
    category = query_of(a.home().category_links()["Black Tea"])["category"]
    a.submit("category", {"number": 5, "page": 1, "category": category})
    assert len(a.category("Black Tea").products()) == 5
    assert len(b.category("Black Tea").products()) == 20


def test_last_page_with_small_page_size(browser):
    category = query_of(browser.home().category_links()["Black Tea"])["category"]
    browser.submit("category", {"number": 5, "page": 1, "category": category})
    page = browser.category("Black Tea", 20)
    assert page.pagination() == ["previous", "15", "16", "17", "18", "19", "20"]
    assert len(page.products()) == 5


def test_product_page(browser):
    first = browser.category("Black Tea").products()[0]
    page = browser.page(first["href"])
    assert page.status == 200
    body = text(page.soup.body)
    assert "Earl Grey (loose)" in body
    assert "Great Black Tea: Earl Grey (loose)" in body
    assert "$ 75.82" in body
    assert any(is_png_data_uri(img.get("src", "")) and img.get("alt") == "Earl Grey (loose)"
               for img in page.select("img"))


def test_product_page_recommends_other_products(browser):
    products = browser.category("Green Tea").products()
    page = browser.page(products[3]["href"])
    # Every product form on the page except the product's own is a recommendation.
    ads = [i["value"] for i in page.select("form[action*=cartAction] input[name=productid]")]
    others = [pid for pid in ads if pid != products[3]["id"]]
    assert 1 <= len(others) <= 3
    assert len(set(others)) == len(others)
    for pid in others:
        assert browser.page("product", id=pid).status == 200


def test_every_product_on_a_page_opens(browser):
    for product in browser.category("White Tea", 2).products():
        page = browser.page(product["href"])
        assert page.status == 200
        assert product["name"] in text(page.soup.body)


@pytest.mark.parametrize("kind", ["product", "category"])
def test_unknown_item_is_not_found(browser, kind):
    params = {"id": 999_999_999} if kind == "product" else {"category": 999_999_999}
    assert browser.get(kind, **params).status_code == 404


@pytest.mark.quirk
@pytest.mark.parametrize("kind", ["product", "category"])
def test_non_numeric_item_is_a_server_error(browser, kind):
    params = {"id": "abc"} if kind == "product" else {"category": "abc"}
    assert browser.get(kind, **params).status_code == 500


@pytest.mark.parametrize("kind", ["product", "category"])
def test_missing_item_parameter_goes_home(browser, kind):
    r = browser.get(kind)
    assert browser.follow(r)[0] == ["/"]
