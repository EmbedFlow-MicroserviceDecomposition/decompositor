import pytest

from conftest import is_png_data_uri, text


def test_about_page(browser):
    page = browser.page("about")
    assert page.status == 200
    assert "About Us" in page.title
    assert sum(is_png_data_uri(img.get("src", "")) for img in page.select("img")) >= 5


def test_status_page(browser):
    page = browser.page("status")
    assert page.status == 200
    assert "TeaStore Service Status" in text(page.soup.body)


def test_database_page_offers_regeneration(browser):
    page = browser.page("database")
    assert page.status == 200
    fields = page.form_fields("dataBaseAction")
    assert {k: fields[k] for k in ("categories", "products", "users", "orders")} == \
           {"categories": "5", "products": "100", "users": "100", "orders": "5"}


def test_ready_endpoint(browser):
    r = browser.get("rest/ready/isready")
    assert r.status_code == 200
    assert r.text.strip() == "true"


@pytest.mark.quirk
@pytest.mark.parametrize("path", ["nonexistent", "error", "loginAction"])
def test_unknown_and_bare_pages_go_home(browser, path):
    assert browser.follow(browser.get(path))[0] == ["/"]


@pytest.mark.parametrize("path", ["", "category", "product", "cart", "login", "order", "profile"])
def test_pages_show_the_category_menu(browser, path):
    params = {}
    if path == "category":
        params = {"category": browser.home().select("li.category-item a")[0]["href"].split("category=")[1].split("&")[0]}
    if path == "product":
        params = {"id": browser.category("Black Tea").products()[0]["id"]}
    if path in ("order", "profile"):
        browser.login("user22")
        browser.add_to_cart(browser.category("Black Tea").products()[0]["id"])
    page = browser.page(path, **params)
    assert page.status == 200
    assert len(page.select("li.category-item a")) == 5
