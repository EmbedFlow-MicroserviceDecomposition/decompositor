import pytest

from purchase_support import UNKNOWN_ID, brand, cart, create_product, product  # noqa: F401

ITEMS = "/cart/storefront/cart/items"


@pytest.mark.quirk
@pytest.mark.parametrize("method,path,body", [
    ("GET", ITEMS, None),
    ("POST", ITEMS, {"productId": 1, "quantity": 1}),
    ("PUT", f"{ITEMS}/1", {"quantity": 1}),
    ("DELETE", f"{ITEMS}/1", None),
    ("POST", f"{ITEMS}/remove", []),
])
def test_anonymous_cannot_use_cart(anonymous, method, path, body):
    # Not 401: an anonymous caller is rejected with 403.
    r = anonymous.request(method, path, json=body) if body is not None else anonymous.request(method, path)
    assert r.status_code == 403


def test_new_customer_has_empty_cart(customer):
    assert customer.ok(ITEMS) == []


def test_add_item_returns_line_and_appears_in_cart(customer, product):
    r = customer.post(ITEMS, json={"productId": product["id"], "quantity": 2})
    assert r.status_code == 200
    body = r.json()
    assert body["productId"] == product["id"]
    assert body["quantity"] == 2
    assert cart(customer) == {product["id"]: 2}


def test_adding_same_product_again_sums_quantities(customer, product):
    customer.post(ITEMS, json={"productId": product["id"], "quantity": 2})
    r = customer.post(ITEMS, json={"productId": product["id"], "quantity": 3})
    assert r.status_code == 200
    assert r.json()["quantity"] == 5
    assert cart(customer) == {product["id"]: 5}


def test_cart_holds_several_products(admin, customer, brand):
    a = create_product(admin, price=1, brand_id=brand["id"])
    b = create_product(admin, price=2, brand_id=brand["id"])
    customer.post(ITEMS, json={"productId": a["id"], "quantity": 1})
    customer.post(ITEMS, json={"productId": b["id"], "quantity": 4})
    assert cart(customer) == {a["id"]: 1, b["id"]: 4}


def test_add_unknown_product_is_not_found(customer, product):
    customer.post(ITEMS, json={"productId": product["id"], "quantity": 1})
    r = customer.post(ITEMS, json={"productId": UNKNOWN_ID, "quantity": 1})
    assert r.status_code == 404
    assert cart(customer) == {product["id"]: 1}


@pytest.mark.parametrize("case", ["zero", "negative", "missing quantity", "missing product"])
def test_add_item_rejects_invalid_input(customer, product, case):
    payload = {"zero": {"productId": product["id"], "quantity": 0},
               "negative": {"productId": product["id"], "quantity": -1},
               "missing quantity": {"productId": product["id"]},
               "missing product": {"quantity": 1}}[case]
    r = customer.post(ITEMS, json=payload)
    assert r.status_code == 400
    assert cart(customer) == {}


def test_update_sets_absolute_quantity(customer, product):
    customer.post(ITEMS, json={"productId": product["id"], "quantity": 2})
    r = customer.put(f"{ITEMS}/{product['id']}", json={"quantity": 7})
    assert r.status_code == 200
    assert r.json()["quantity"] == 7
    assert cart(customer) == {product["id"]: 7}


def test_update_of_product_not_in_cart_adds_it(customer, product):
    r = customer.put(f"{ITEMS}/{product['id']}", json={"quantity": 3})
    assert r.status_code == 200
    assert cart(customer) == {product["id"]: 3}


def test_update_unknown_product_is_not_found(customer):
    r = customer.put(f"{ITEMS}/{UNKNOWN_ID}", json={"quantity": 1})
    assert r.status_code == 404
    assert cart(customer) == {}


@pytest.mark.parametrize("quantity", [0, -5])
def test_update_rejects_non_positive_quantity(customer, product, quantity):
    customer.post(ITEMS, json={"productId": product["id"], "quantity": 2})
    r = customer.put(f"{ITEMS}/{product['id']}", json={"quantity": quantity})
    assert r.status_code == 400
    assert cart(customer) == {product["id"]: 2}


def test_delete_removes_only_that_product(admin, customer, brand):
    a = create_product(admin, price=1, brand_id=brand["id"])
    b = create_product(admin, price=2, brand_id=brand["id"])
    customer.post(ITEMS, json={"productId": a["id"], "quantity": 1})
    customer.post(ITEMS, json={"productId": b["id"], "quantity": 2})
    r = customer.delete(f"{ITEMS}/{a['id']}")
    assert r.status_code == 204
    assert cart(customer) == {b["id"]: 2}


def test_delete_of_absent_product_is_no_content(customer):
    assert customer.delete(f"{ITEMS}/{UNKNOWN_ID}").status_code == 204
    assert cart(customer) == {}


def test_remove_partial_quantity_decreases_line(customer, product):
    customer.post(ITEMS, json={"productId": product["id"], "quantity": 5})
    r = customer.post(f"{ITEMS}/remove", json=[{"productId": product["id"], "quantity": 2}])
    assert r.status_code == 200
    assert [(i["productId"], i["quantity"]) for i in r.json()] == [(product["id"], 3)]
    assert cart(customer) == {product["id"]: 3}


@pytest.mark.parametrize("quantity", [4, 10])
def test_remove_whole_or_more_deletes_line(customer, product, quantity):
    customer.post(ITEMS, json={"productId": product["id"], "quantity": 4})
    r = customer.post(f"{ITEMS}/remove", json=[{"productId": product["id"], "quantity": quantity}])
    assert r.status_code == 200
    assert r.json() == []
    assert cart(customer) == {}


def test_remove_of_absent_product_changes_nothing(customer, product):
    customer.post(ITEMS, json={"productId": product["id"], "quantity": 1})
    r = customer.post(f"{ITEMS}/remove", json=[{"productId": UNKNOWN_ID, "quantity": 1}])
    assert r.status_code == 200
    assert r.json() == []
    assert cart(customer) == {product["id"]: 1}


def test_remove_with_conflicting_duplicate_lines_is_rejected(customer, product):
    customer.post(ITEMS, json={"productId": product["id"], "quantity": 5})
    r = customer.post(f"{ITEMS}/remove", json=[{"productId": product["id"], "quantity": 1},
                                             {"productId": product["id"], "quantity": 2}])
    assert r.status_code == 400
    assert cart(customer) == {product["id"]: 5}


@pytest.mark.quirk
def test_remove_with_identical_duplicate_lines_applies_each(customer, product):
    customer.post(ITEMS, json={"productId": product["id"], "quantity": 3})
    r = customer.post(f"{ITEMS}/remove", json=[{"productId": product["id"], "quantity": 1},
                                             {"productId": product["id"], "quantity": 1}])
    assert r.status_code == 200
    assert cart(customer) == {product["id"]: 1}


def test_remove_rejects_zero_quantity(customer, product):
    customer.post(ITEMS, json={"productId": product["id"], "quantity": 2})
    r = customer.post(f"{ITEMS}/remove", json=[{"productId": product["id"], "quantity": 0}])
    assert r.status_code == 400
    assert cart(customer) == {product["id"]: 2}


def test_carts_are_private_to_each_customer(shop, customer, product):
    other = shop.new_customer()
    customer.post(ITEMS, json={"productId": product["id"], "quantity": 2})
    assert cart(other) == {}
    assert other.delete(f"{ITEMS}/{product['id']}").status_code == 204
    other.post(f"{ITEMS}/remove", json=[{"productId": product["id"], "quantity": 2}])
    assert cart(customer) == {product["id"]: 2}


def test_admin_has_its_own_cart(admin, customer, product):
    assert admin.post(ITEMS, json={"productId": product["id"], "quantity": 1}).status_code == 200
    try:
        assert cart(admin).get(product["id"]) == 1
        assert cart(customer) == {}
    finally:
        admin.delete(f"{ITEMS}/{product['id']}")
    assert product["id"] not in cart(admin)


@pytest.mark.quirk
def test_unpublished_product_can_be_added(admin, customer, brand):
    hidden = create_product(admin, price=3, brand_id=brand["id"], isPublished=False)
    r = customer.post(ITEMS, json={"productId": hidden["id"], "quantity": 1})
    assert r.status_code == 200
    assert cart(customer) == {hidden["id"]: 1}


@pytest.mark.quirk
def test_quantity_overflows_past_integer_limit(customer, product):
    customer.post(ITEMS, json={"productId": product["id"], "quantity": 2147483647})
    r = customer.post(ITEMS, json={"productId": product["id"], "quantity": 1})
    assert r.status_code == 200
    assert r.json()["quantity"] == -2147483648
