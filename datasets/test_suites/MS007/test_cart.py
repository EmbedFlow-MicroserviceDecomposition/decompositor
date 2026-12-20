import pytest

from conftest import assert_totals, lines, unique


def test_new_cart_is_empty(api, cart_id):
    cart = api.cart(cart_id)
    assert lines(cart) == {}
    assert_totals(cart, {})


@pytest.mark.parametrize("item,quantity", [
    ("329199", 1), ("329199", 3), ("165614", 1), ("444436", 1), ("165954", 9), ("444435", 1), ("329299", 1),
    ("329299", 2), ("329299", 3)])
def test_pricing_and_shipping(api, cart_id, item, quantity):
    api.add(cart_id, item, quantity)
    cart = api.cart(cart_id)
    assert lines(cart) == {item: quantity}
    assert_totals(cart, {item: quantity})


def test_several_items(api, cart_id):
    api.add(cart_id, "165613")
    api.add(cart_id, "329299", 2)
    cart = api.cart(cart_id)
    assert lines(cart) == {"165613": 1, "329299": 2}
    assert_totals(cart, lines(cart))


def test_same_item_is_merged(api, cart_id):
    api.add(cart_id, "329199", 2)
    assert lines(api.add(cart_id, "329199", 3)) == {"329199": 5}


def test_promotion_on_line(api, cart_id):
    api.add(cart_id, "329299", 2)
    line = api.cart(cart_id)["shoppingCartItemList"][0]
    assert line["price"] == pytest.approx(34.99 * 0.75)
    assert line["promoSavings"] == pytest.approx(-34.99 * 0.25)
    assert line["product"]["price"] == 34.99


@pytest.mark.quirk
def test_add_response_shows_list_price_on_line(api, cart_id):
    cart = api.add(cart_id, "329299")
    assert cart["shoppingCartItemList"][0]["price"] == 34.99
    assert cart["cartItemTotal"] == pytest.approx(34.99 * 0.75)


def test_remove_some(api, cart_id):
    api.add(cart_id, "329199", 3)
    cart = api.remove(cart_id, "329199", 1)
    assert lines(cart) == {"329199": 2}
    assert_totals(cart, {"329199": 2})


@pytest.mark.parametrize("quantity", [2, 99])
def test_remove_line(api, cart_id, quantity):
    api.add(cart_id, "329199", 2)
    api.add(cart_id, "165954")
    assert lines(api.remove(cart_id, "329199", quantity)) == {"165954": 1}


def test_remove_absent_item(api, cart_id):
    api.add(cart_id, "165954")
    assert lines(api.remove(cart_id, "329199")) == {"165954": 1}


def test_unknown_product_is_ignored(api, cart_id):
    assert lines(api.add(cart_id, "nope")) == {}


@pytest.mark.quirk
def test_zero_quantity_line_is_charged_shipping(api, cart_id):
    cart = api.add(cart_id, "329299", 0)
    assert lines(cart) == {"329299": 0}
    assert cart["cartTotal"] == pytest.approx(2.99)


@pytest.mark.quirk
def test_negative_quantity(api, cart_id):
    cart = api.add(cart_id, "329199", -2)
    assert lines(cart) == {"329199": -2}
    assert cart["cartTotal"] == pytest.approx(-17.0)


@pytest.mark.quirk
def test_non_numeric_quantity_returns_empty_cart(api, cart_id):
    api.add(cart_id, "329199")
    assert lines(api.add(cart_id, "329199", "abc")) == {}
    assert lines(api.cart(cart_id)) == {"329199": 1}


def test_checkout_empties_cart(api, cart_id):
    api.add(cart_id, "329299", 3)
    cart = api.json("POST", f"/cart/checkout/{cart_id}")
    assert lines(cart) == {}
    assert_totals(cart, {})
    assert lines(api.cart(cart_id)) == {}


def test_transfer_temporary_cart(api, cart_id):
    temp = unique("tmp")
    api.add(temp, "444435")
    api.add(cart_id, "329199")
    cart = api.json("POST", f"/cart/{cart_id}/{temp}")
    assert lines(cart) == {"444435": 1}
    assert_totals(cart, {"444435": 1})


def test_carts_are_separate(api, cart_id):
    api.add(cart_id, "329199")
    assert lines(api.cart(unique("cart"))) == {}
