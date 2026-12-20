import pytest


def test_login(shop, user):
    r = shop.login(user)
    assert (r.status, r.location) == (302, "/")
    assert shop.message(r) == "You are logged in!"
    assert shop.get("/").signed_in


def test_login_from_cart_returns_to_cart(shop, user):
    r = shop.login(user, referer="http://x/tools.descartes.teastore.webui/cart")
    assert r.location == "/cart"


@pytest.mark.parametrize("name,password", [("user5", "wrong"), ("nobody-here", "password"), ("user5", "")])
def test_bad_credentials(shop, name, password):
    r = shop.login(name, password)
    assert (r.status, r.location) == (302, "/login")
    assert shop.message(r) == "You used wrong credentials!"
    assert not shop.get("/").signed_in


@pytest.mark.quirk
def test_login_without_fields_redirects_home(shop):
    r = shop.post("/loginAction")
    assert (r.status, r.location) == (302, "/")


def test_logout_clears_session_and_cart(member, catalogue):
    member.add(catalogue["products"][0]["id"])
    r = member.logout()
    assert r.location == "/"
    assert member.message(r) == "You are logged out!"
    assert not member.get("/").signed_in
    assert member.cart().cart() == {}


def test_profile(member, user):
    page = member.get("/profile")
    assert page.status == 200
    rows = page.rows()
    assert ["Username", user] in rows
    assert ["Email", f"{user}@teastore.com"] in rows
    assert ["ID", "Time", "Price", "Address Name", "Address"] in rows


def test_sessions_are_independent(member, shop, catalogue):
    other = type(shop)()
    member.add(catalogue["products"][0]["id"])
    assert other.cart().cart() == {}
    assert not other.get("/").signed_in
