from decimal import Decimal

import pytest


def two_products(browser, category="Black Tea"):
    products = browser.category(category).products()
    return products[0], products[1]


def test_new_visitor_has_an_empty_cart(browser):
    page = browser.page("cart")
    assert page.status == 200
    assert page.cart()[0] == {}


def test_add_to_cart(browser):
    earl, _ = two_products(browser)
    targets, page = browser.add_to_cart(earl["id"])
    assert targets == ["/cart"]
    assert f"Success! Product {earl['id']} is added to cart!" in page.alerts()
    lines, total = page.cart()
    assert lines == {earl["id"]: ("Earl Grey (loose)", 1, Decimal("75.82"), Decimal("75.82"))}
    assert total == Decimal("75.82")


def test_message_is_shown_once(browser):
    earl, _ = two_products(browser)
    browser.add_to_cart(earl["id"])
    assert browser.page("cart").alerts() == []


def test_adding_again_increases_quantity(browser):
    earl, _ = two_products(browser)
    browser.add_to_cart(earl["id"])
    browser.add_to_cart(earl["id"])
    lines, total = browser.cart()
    assert lines[earl["id"]][1:] == (2, Decimal("75.82"), Decimal("151.64"))
    assert total == Decimal("151.64")


def test_cart_with_several_products(browser):
    a, b = two_products(browser)
    green = browser.category("Green Tea").products()[0]
    for p in (a, b, green, b):
        browser.add_to_cart(p["id"])
    lines, total = browser.cart()
    assert set(lines) == {a["id"], b["id"], green["id"]}
    assert lines[b["id"]][1] == 2
    assert total == a["price"] + 2 * b["price"] + green["price"]


def test_update_quantities(browser):
    a, b = two_products(browser)
    browser.add_to_cart(a["id"])
    browser.add_to_cart(b["id"])
    targets, page = browser.submit("cartAction", {f"orderitem_{a['id']}": 3, f"orderitem_{b['id']}": 5,
                                                  "updateCartQuantities": "Update Cart"})
    assert targets == ["/cart"]
    assert "Success! Your cart is updated!" in page.alerts()
    lines, total = page.cart()
    assert (lines[a["id"]][1], lines[b["id"]][1]) == (3, 5)
    assert total == 3 * a["price"] + 5 * b["price"]


def test_update_ignores_products_not_in_cart(browser):
    a, b = two_products(browser)
    browser.add_to_cart(a["id"])
    browser.submit("cartAction", {f"orderitem_{b['id']}": 4, "updateCartQuantities": "Update Cart"})
    assert set(browser.cart()[0]) == {a["id"]}


@pytest.mark.quirk
def test_quantity_zero_is_ignored(browser):
    a, _ = two_products(browser)
    browser.add_to_cart(a["id"])
    browser.add_to_cart(a["id"])
    browser.submit("cartAction", {f"orderitem_{a['id']}": 0, "updateCartQuantities": "Update Cart"})
    assert browser.cart()[0][a["id"]][1] == 2


@pytest.mark.quirk
@pytest.mark.parametrize("value", ["-2", "x", "1.5"])
def test_invalid_quantity_is_a_server_error(browser, value):
    a, _ = two_products(browser)
    browser.add_to_cart(a["id"])
    r = browser.post("cartAction", {f"orderitem_{a['id']}": value, "updateCartQuantities": "Update Cart"})
    assert r.status_code == 500
    assert browser.cart()[0][a["id"]][1] == 1


def test_remove_from_cart(browser):
    a, b = two_products(browser)
    browser.add_to_cart(a["id"])
    browser.add_to_cart(b["id"])
    targets, page = browser.submit("cartAction", {f"removeProduct_{a['id']}": ""})
    assert targets == ["/cart"]
    assert f"Success! Product {a['id']} is removed from cart!" in page.alerts()
    assert set(page.cart()[0]) == {b["id"]}
    assert page.cart()[1] == b["price"]


def test_removing_the_last_item_empties_the_cart(browser):
    a, _ = two_products(browser)
    browser.add_to_cart(a["id"])
    browser.submit("cartAction", {f"removeProduct_{a['id']}": ""})
    assert browser.cart()[0] == {}


def test_adding_an_unknown_product_is_not_found(browser):
    a, _ = two_products(browser)
    browser.add_to_cart(a["id"])
    r = browser.post("cartAction", {"productid": 999_999_999, "addToCart": "Add to Cart"})
    assert r.status_code == 404
    assert set(browser.cart()[0]) == {a["id"]}


def test_carts_belong_to_one_visitor(new_browser):
    alice, bob = new_browser(), new_browser()
    a, b = two_products(alice)
    alice.add_to_cart(a["id"])
    bob.add_to_cart(b["id"])
    assert set(alice.cart()[0]) == {a["id"]}
    assert set(bob.cart()[0]) == {b["id"]}


def test_cart_shows_recommendations(browser):
    a, _ = two_products(browser)
    browser.add_to_cart(a["id"])
    page = browser.page("cart")
    ads = [i["value"] for i in page.select("form[action*=cartAction] input[name=productid]") if i["value"] != a["id"]]
    assert 1 <= len(ads) <= 3
    assert len(set(ads)) == len(ads)


def test_cart_survives_login(browser):
    a, b = two_products(browser)
    browser.add_to_cart(a["id"])
    browser.add_to_cart(b["id"])
    browser.login("user11")
    assert set(browser.cart()[0]) == {a["id"], b["id"]}


def test_logout_empties_the_cart(browser):
    a, _ = two_products(browser)
    browser.login("user12")
    browser.add_to_cart(a["id"])
    browser.logout()
    assert browser.cart()[0] == {}
