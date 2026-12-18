"""Shopping cart, delivery addresses and promotion pricing."""
import pytest

from conftest import failed, ok, register_member, rejected


def test_cart_add_merges_same_sku(member, product):
    member.add_to_cart(product, quantity=2)
    item = member.add_to_cart(product, quantity=3)
    assert item["quantity"] == 5
    assert len(member.cart()) == 1


def test_cart_quantity_delete_and_clear(member, admin):
    a, b = admin.new_product(), admin.new_product()
    first, second = member.add_to_cart(a), member.add_to_cart(b)
    member.data("/cart/update/quantity", id=first["id"], quantity=4)
    assert {c["id"]: c["quantity"] for c in member.cart()} == {first["id"]: 4, second["id"]: 1}
    assert member.do("/cart/delete", params={"ids": [first["id"]]}) == 1
    assert [c["id"] for c in member.cart()] == [second["id"]]
    assert member.do("/cart/clear") >= 1
    assert member.cart() == []


@pytest.mark.quirk
def test_clearing_a_never_used_cart_reports_failure(member):
    failed(member.post("/cart/clear"))


def test_cart_is_private(http, member, product):
    item = member.add_to_cart(product)
    other = register_member(http)
    assert other.cart() == []
    failed(other.get("/cart/update/quantity", id=item["id"], quantity=9))
    failed(other.post("/cart/delete", params={"ids": [item["id"]]}))
    assert member.cart()[0]["quantity"] == 1


def test_cart_product_options_and_change_of_sku(member, admin):
    category = admin.new_attribute_category()
    spec = admin.new_attribute(category["id"], 0)
    product = admin.new_product(productAttributeCategoryId=category["id"],
                                skus=((100, 5, None), (200, 7, None)))
    options = member.data(f"/cart/getProduct/{product['id']}")
    assert [a["name"] for a in options["productAttributeList"]] == [spec["name"]]
    assert sorted(s["price"] for s in options["skuStockList"]) == [100, 200]

    item = member.add_to_cart(product)
    other = product["skus"][1]
    change = dict(item, productSkuId=other["id"], productSkuCode=other["skuCode"], price=other["price"],
                  quantity=2)
    assert member.do("/cart/update/attr", json=change) == 1
    assert [(c["productSkuId"], c["quantity"]) for c in member.cart()] == [(other["id"], 2)]


def promotion(member, ids):
    return member.data("/cart/list/promotion", cartIds=ids)


def test_promotion_single_item_price(member, admin):
    product = admin.new_product(skus=((100, 10, 80),), promotionType=1)
    item = member.add_to_cart(product, quantity=2)
    row = promotion(member, [item["id"]])[0]
    assert (row["price"], row["reduceAmount"], row["realStock"]) == (100, 20, 10)


@pytest.mark.parametrize("quantity,reduce", [(1, 0), (2, 20), (3, 20)])
def test_promotion_ladder_discount(member, admin, quantity, reduce):
    product = admin.new_product(promotionType=3, productLadderList=[{"count": 2, "discount": 0.8, "price": 0}])
    item = member.add_to_cart(product, quantity=quantity)
    assert float(promotion(member, [item["id"]])[0]["reduceAmount"]) == reduce


def test_promotion_full_reduction_below_threshold(member, admin):
    product = admin.new_product(promotionType=4,
                                productFullReductionList=[{"fullPrice": 200, "reducePrice": 30}])
    item = member.add_to_cart(product)
    assert float(promotion(member, [item["id"]])[0]["reduceAmount"]) == 0


def test_promotion_full_reduction_is_shared_between_lines(member, admin):
    product = admin.new_product(skus=((100, 10, None), (100, 10, None)), promotionType=4,
                                productFullReductionList=[{"fullPrice": 200, "reducePrice": 30}])
    items = [member.add_to_cart(product, sku=s) for s in product["skus"]]
    rows = promotion(member, [i["id"] for i in items])
    assert [float(r["reduceAmount"]) for r in rows] == [15, 15]


@pytest.mark.quirk
def test_single_item_promotion_without_stored_price_is_a_server_error(member, admin):
    # /product/create never saves the SKU promotion price, so pricing such a cart crashes.
    product = admin.new_product(promotionType=1)
    item = member.add_to_cart(product)
    rejected(member.get("/cart/list/promotion", cartIds=item["id"]))


def test_promotion_list_of_empty_cart(member):
    assert member.data("/cart/list/promotion") == []


def test_address_crud_and_default(member):
    first = member.new_address(defaultStatus=1)
    second = member.new_address()
    assert member.data(f"/member/address/{first['id']}")["name"] == first["name"]
    change = dict(second, defaultStatus=1, city="elsewhere")
    assert member.do(f"/member/address/update/{second['id']}", json=change) == 1
    rows = {a["id"]: a for a in member.data("/member/address/list")}
    assert rows[second["id"]]["defaultStatus"] == 1 and rows[second["id"]]["city"] == "elsewhere"
    assert rows[first["id"]]["defaultStatus"] == 0
    assert member.do(f"/member/address/delete/{first['id']}") == 1
    assert [a["id"] for a in member.data("/member/address/list")] == [second["id"]]
    failed(member.post(f"/member/address/delete/{first['id']}"))


def test_address_is_private(http, member):
    address = member.new_address()
    other = register_member(http)
    assert other.data(f"/member/address/{address['id']}") is None
    failed(other.post(f"/member/address/delete/{address['id']}"))
    failed(other.post(f"/member/address/update/{address['id']}", json=dict(address, city="x")))
    assert member.data(f"/member/address/{address['id']}")["city"] == "c"


@pytest.mark.quirk
def test_address_update_without_default_flag_is_a_server_error(member):
    address = member.new_address()
    rejected(member.post(f"/member/address/update/{address['id']}", json={"city": "x"}))


@pytest.mark.quirk
def test_cart_keeps_the_price_the_client_sends(member, product):
    assert member.add_to_cart(product, price=0.01)["price"] == 0.01
