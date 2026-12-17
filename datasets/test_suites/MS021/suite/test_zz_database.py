"""Database regeneration through the store's own page. Runs last; it resets users and orders."""
from conftest import BLACK_TEA_FIRST, CATEGORIES, REGENERATE_TIMEOUT, text, wait_until_usable
from test_account import ORDER, orders


def test_regenerating_the_database_resets_orders_and_keeps_the_catalogue(new_browser):
    shopper = new_browser()
    earl = shopper.category("Black Tea").products()[0]
    shopper.login("user30")
    shopper.add_to_cart(earl["id"])
    shopper.submit("cartAction", {"proceedtoCheckout": "x"})
    shopper.submit("cartAction", {**ORDER, "firstname": "Before", "lastname": "Regeneration", "confirm": "Confirm"})
    assert any(o[1] == "Before Regeneration" for o in orders(shopper))

    admin = new_browser()
    r = admin.get("dataBaseAction", categories=5, products=100, users=100, orders=5, confirm="Confirm")
    assert r.status_code in (301, 302, 303)
    wait_until_usable(REGENERATE_TIMEOUT)

    after = new_browser()
    labels = [text(a) for a in after.home().select("li.category-item a")]
    assert labels == [f"{name} {description}" for name, description in CATEGORIES]
    products = after.category("Black Tea").products()
    assert [(p["name"], p["price"]) for p in products[:4]] == BLACK_TEA_FIRST
    after.login("user30")
    assert all(o[1] != "Before Regeneration" for o in orders(after))
    assert after.is_logged_in()
