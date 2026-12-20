import pytest

from conftest import ORDER_FORM, text


def ids(catalogue, n=2):
    return [p["id"] for p in catalogue["products"][:n]]


def price(catalogue, pid):
    return next(p["price"] for p in catalogue["products"] if p["id"] == pid)


def test_empty_cart(shop):
    page = shop.cart()
    assert page.cart() == {} and page.status == 200


def test_add_product(shop, catalogue):
    pid = ids(catalogue)[0]
    r = shop.add(pid)
    assert (r.status, r.location) == (302, "/cart")
    assert shop.message(r) == f"Product {pid} is added to cart!"
    page = shop.cart()
    assert page.cart() == {pid: 1}
    assert page.cart_total() == pytest.approx(price(catalogue, pid))


def test_add_twice_increments(shop, catalogue):
    pid = ids(catalogue)[0]
    shop.add(pid)
    shop.add(pid)
    assert shop.cart().cart() == {pid: 2}
    assert shop.cart().cart_total() == pytest.approx(2 * price(catalogue, pid))


def test_add_unknown_product(shop):
    page = shop.add(999999)
    assert page.status == 404


def test_update_quantities(shop, catalogue):
    a, b = ids(catalogue)
    shop.add(a)
    shop.add(b)
    r = shop.action(**{f"orderitem_{a}": "3", f"orderitem_{b}": "4", "updateCartQuantities": "Update Cart"})
    assert r.location == "/cart"
    assert shop.message(r) == "Your cart is updated!"
    page = shop.cart()
    assert page.cart() == {a: 3, b: 4}
    assert page.cart_total() == pytest.approx(3 * price(catalogue, a) + 4 * price(catalogue, b))


@pytest.mark.quirk
@pytest.mark.parametrize("quantity", ["0", "-2"])
def test_update_ignores_non_positive_quantity(shop, catalogue, quantity):
    pid = ids(catalogue)[0]
    shop.add(pid)
    shop.action(**{f"orderitem_{pid}": quantity, "updateCartQuantities": "Update Cart"})
    assert shop.cart().cart() == {pid: 1}


@pytest.mark.quirk
def test_update_non_numeric_quantity(shop, catalogue):
    pid = ids(catalogue)[0]
    shop.add(pid)
    r = shop.action(**{f"orderitem_{pid}": "x", "updateCartQuantities": "Update Cart"})
    assert r.status == 500


def test_remove_product(shop, catalogue):
    a, b = ids(catalogue)
    shop.add(a)
    shop.add(b)
    r = shop.action(**{f"removeProduct_{a}": ""})
    assert r.location == "/cart"
    assert shop.message(r) == f"Product {a} is removed from cart!"
    assert shop.cart().cart() == {b: 1}


def test_checkout_requires_login(shop, catalogue):
    shop.add(ids(catalogue)[0])
    r = shop.action(proceedtoCheckout="Proceed to Checkout")
    assert (r.status, r.location) == (302, "/login")


def test_checkout_keeps_cart_over_login(shop, catalogue, user):
    pid = ids(catalogue)[0]
    shop.add(pid)
    shop.login(user)
    assert shop.cart().cart() == {pid: 1}


def test_checkout_opens_order_form(member, catalogue):
    pid = ids(catalogue)[0]
    member.add(pid)
    r = member.action(**{f"orderitem_{pid}": "2", "proceedtoCheckout": "Proceed to Checkout"})
    assert r.location == "/order"
    page = member.get("/order")
    assert (page.status, page.title) == (200, "TeaStore Order")
    for name in ORDER_FORM:
        if name != "cardtype":
            assert f'name="{name}"' in page.html
    assert member.cart().cart() == {pid: 2}


def orders(shop):
    return {r[0]: r for r in shop.get("/profile").rows() if len(r) == 5 and r[0].isdigit()}


def test_place_order(member, catalogue):
    a, b = ids(catalogue)
    before = orders(member)
    member.add(a)
    member.add(a)
    member.add(b)
    r = member.action(**ORDER_FORM)
    assert (r.status, r.location) == (302, "/")
    assert member.message(r) == "Your order is confirmed!"
    assert member.cart().cart() == {}
    after = orders(member)
    new = [after[k] for k in set(after) - set(before)]
    assert len(new) >= 1
    total = 2 * price(catalogue, a) + price(catalogue, b)
    assert any(float(row[2].lstrip("$ ")) == pytest.approx(total)
               and row[3] == "Ada Lovelace" and row[4] == "1 Test Street, Testville" for row in new)


def test_order_persists_across_sessions(member, shop, catalogue, user):
    member.add(ids(catalogue)[0])
    member.action(**ORDER_FORM)
    mine = orders(member)
    other = type(shop)()
    other.login(user)
    assert set(mine) <= set(orders(other))


def test_confirm_with_missing_field(member, catalogue):
    pid = ids(catalogue)[0]
    member.add(pid)
    form = dict(ORDER_FORM)
    del form["address1"]
    r = member.action(**form)
    assert (r.status, r.location) == (302, "/order")
    assert member.cart().cart() == {pid: 1}


@pytest.mark.quirk
def test_confirm_bad_expiry_date(member, catalogue):
    member.add(ids(catalogue)[0])
    r = member.action(**dict(ORDER_FORM, expirydate="2030-12"))
    assert r.status == 500
    assert "500: Internal Exception" in text(r.html)


@pytest.mark.quirk
def test_confirm_without_login_is_not_found(shop, catalogue):
    pid = ids(catalogue)[0]
    shop.add(pid)
    r = shop.action(**ORDER_FORM)
    assert r.status == 404
