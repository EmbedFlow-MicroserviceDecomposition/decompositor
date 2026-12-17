from decimal import Decimal

import pytest

from conftest import BASE_URL, money, text

ORDER = {"firstname": "Jon", "lastname": "Snow", "address1": "Castle Black 1", "address2": "The Wall, North",
         "cardtype": "visa", "cardnumber": "4111111111111111", "expirydate": "12/2031"}


def orders(browser):
    """Order rows on the profile page as (price, name, address)."""
    page = browser.page("profile")
    rows = page.select("table")[1].select("tr")[1:]
    out = []
    for row in rows:
        cells = [text(td) for td in row.select("td")]
        out.append((money(cells[2]), cells[3], cells[4]))
    return out


def checkout(browser, products, user):
    browser.login(user)
    for p in products:
        browser.add_to_cart(p["id"])
    return browser.submit("cartAction", {"proceedtoCheckout": "Proceed to Checkout"})


# login and logout

def test_login_page(browser):
    page = browser.page("login")
    assert page.status == 200
    fields = page.form_fields("loginAction")
    assert {"username", "password"} <= set(fields)


def test_login(browser):
    assert not browser.is_logged_in()
    targets, page = browser.login("user4")
    assert targets == ["/"]
    assert "Success! You are logged in!" in page.alerts()
    assert browser.is_logged_in()


@pytest.mark.parametrize("user", ["user0", "user99"])
def test_seeded_users_can_log_in(browser, user):
    assert browser.login(user)[0] == ["/"]
    assert browser.is_logged_in()


@pytest.mark.parametrize("user,password", [("user4", "wrong"), ("user100", "password"), ("nobody", "password"),
                                           ("user4", "")])
def test_bad_credentials_are_refused(browser, user, password):
    targets, page = browser.login(user, password)
    assert targets == ["/login"]
    assert "Warning! You used wrong credentials!" in page.alerts()
    assert not browser.is_logged_in()


@pytest.mark.quirk
def test_usernames_are_case_insensitive(browser):
    assert browser.login("USER4")[0] == ["/"]
    assert "user4" in text(browser.page("profile").select("table")[0])


def test_login_without_password_field_goes_home(browser):
    targets, _ = browser.submit("loginAction", {"username": "user4"})
    assert targets == ["/"]
    assert not browser.is_logged_in()


def test_login_from_the_cart_returns_to_the_cart(browser):
    targets, page = browser.login("user5", referer=f"{BASE_URL}/cart")
    assert targets == ["/cart"]
    assert "Success! You are logged in!" in page.alerts()


def test_logout(browser):
    browser.login("user6")
    targets, page = browser.logout()
    assert targets == ["/"]
    assert "Success! You are logged out!" in page.alerts()
    assert not browser.is_logged_in()


def test_sessions_are_per_visitor(new_browser):
    a, b = new_browser(), new_browser()
    a.login("user7")
    assert a.is_logged_in()
    assert not b.is_logged_in()


@pytest.mark.quirk
@pytest.mark.parametrize("user,password", [("user8", "wrong"), ("nobody", "password")])
def test_failed_login_keeps_the_current_session(browser, user, password):
    browser.login("user8")
    targets, _ = browser.login(user, password)
    assert targets == ["/"]
    assert browser.is_logged_in()
    assert "user8" in text(browser.page("profile").select("table")[0])


# profile

def test_profile_needs_login(browser):
    assert browser.follow(browser.get("profile"))[0] == ["/"]


def test_profile_shows_the_user(browser):
    browser.login("user9")
    page = browser.page("profile")
    info = text(page.select("table")[0])
    assert "Username user9" in info
    assert "Email user9@teastore.com" in info
    assert "Real Name" in info


# checkout

def test_checkout_needs_login(browser):
    earl = browser.category("Black Tea").products()[0]
    browser.add_to_cart(earl["id"])
    targets, _ = browser.submit("cartAction", {"proceedtoCheckout": "Proceed to Checkout"})
    assert targets == ["/login"]
    assert set(browser.cart()[0]) == {earl["id"]}


def test_checkout_with_empty_cart_goes_home(browser):
    browser.login("user13")
    assert browser.follow(browser.get("order"))[0] == ["/"]


def test_checkout_shows_the_order_form(browser):
    earl = browser.category("Black Tea").products()[0]
    targets, page = checkout(browser, [earl], "user14")
    assert targets == ["/order"]
    assert page.status == 200
    assert set(ORDER) | {"confirm"} <= set(page.form_fields("cartAction"))


def test_checkout_saves_changed_quantities(browser):
    earl = browser.category("Black Tea").products()[0]
    browser.login("user15")
    browser.add_to_cart(earl["id"])
    targets, _ = browser.submit("cartAction", {f"orderitem_{earl['id']}": 4, "proceedtoCheckout": "x"})
    assert targets == ["/order"]
    assert browser.cart()[0][earl["id"]][1] == 4


def test_place_order(browser):
    black = browser.category("Black Tea").products()
    green = browser.category("Green Tea").products()[2]
    checkout(browser, [black[0], black[0], black[1], green], "user16")
    before = orders(browser)
    targets, page = browser.submit("cartAction", {**ORDER, "confirm": "Confirm"})
    assert targets == ["/"]
    assert "Success! Your order is confirmed!" in page.alerts()
    assert browser.cart()[0] == {}
    after = orders(browser)
    assert len(after) == len(before) + 1
    new = [o for o in after if o not in before] or [after[-1]]
    total = 2 * black[0]["price"] + black[1]["price"] + green["price"]
    assert (total, "Jon Snow", "Castle Black 1, The Wall, North") in new


def test_orders_are_per_user(new_browser):
    a, b = new_browser(), new_browser()
    earl = a.category("Black Tea").products()[0]
    checkout(a, [earl], "user17")
    b.login("user18")
    before_b = orders(b)
    a.submit("cartAction", {**ORDER, "lastname": "Unique", "confirm": "Confirm"})
    assert orders(b) == before_b
    assert any(o[1] == "Jon Unique" for o in orders(a))


@pytest.mark.parametrize("missing", list(ORDER))
def test_incomplete_order_form_is_shown_again(browser, missing):
    earl = browser.category("Black Tea").products()[0]
    checkout(browser, [earl], "user19")
    before = orders(browser)
    data = {k: v for k, v in ORDER.items() if k != missing}
    targets, _ = browser.submit("cartAction", {**data, "confirm": "Confirm"})
    assert targets == ["/order"]
    assert set(browser.cart()[0]) == {earl["id"]}
    assert orders(browser) == before


@pytest.mark.quirk
@pytest.mark.parametrize("expiry", ["2031-12", "13/2031", "soon"])
def test_bad_expiry_date_is_a_server_error(browser, expiry):
    earl = browser.category("Black Tea").products()[0]
    checkout(browser, [earl], "user20")
    before = orders(browser)
    r = browser.post("cartAction", {**ORDER, "expirydate": expiry, "confirm": "Confirm"})
    assert r.status_code == 500
    assert orders(browser) == before


@pytest.mark.quirk
def test_confirming_without_login_is_not_found(browser):
    earl = browser.category("Black Tea").products()[0]
    browser.add_to_cart(earl["id"])
    r = browser.post("cartAction", {**ORDER, "confirm": "Confirm"})
    assert r.status_code == 404
    assert set(browser.cart()[0]) == {earl["id"]}


def test_order_total_uses_quantities(browser):
    p = browser.category("Herbal Tea").products()[5]
    browser.login("user21")
    browser.add_to_cart(p["id"])
    browser.submit("cartAction", {f"orderitem_{p['id']}": 7, "updateCartQuantities": "x"})
    browser.submit("cartAction", {"proceedtoCheckout": "x"})
    browser.submit("cartAction", {**ORDER, "firstname": "Seven", "confirm": "Confirm"})
    assert any(o[0] == 7 * p["price"] and o[1] == "Seven Snow" for o in orders(browser))
    assert Decimal(7) * p["price"] > 0
