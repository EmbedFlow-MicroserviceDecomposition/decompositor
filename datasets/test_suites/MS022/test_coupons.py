"""Coupon administration, collecting coupons and spending them on orders."""
import pytest

from conftest import ALL, failed, ok, register_member, rejected


def collect(member, coupon):
    member.do(f"/member/coupon/add/{coupon['id']}")


def history(admin, coupon):
    return admin.data("/couponHistory/list", couponId=coupon["id"], pageSize=ALL)["list"]


def ids(rows):
    return [r["id"] for r in rows]


def product_scope(product):
    return [{"productId": product["id"], "productName": product["name"], "productSn": product["productSn"]}]


def category_scope(product):
    return [{"productCategoryId": product["productCategoryId"], "productCategoryName": "c",
             "parentCategoryName": "p"}]


def test_coupon_crud(admin):
    coupon = admin.new_coupon(amount=15, publishCount=5)
    item = admin.data(f"/coupon/{coupon['id']}")
    assert (item["amount"], item["count"], item["receiveCount"], item["useCount"]) == (15, 5, 0, 0)
    assert admin.data("/coupon/list", name=coupon["name"], type=0)["total"] == 1
    assert admin.data("/coupon/list", name=coupon["name"], type=3)["total"] == 0
    item["amount"] = 25
    assert admin.do(f"/coupon/update/{coupon['id']}", json=item) == 1
    assert admin.data(f"/coupon/{coupon['id']}")["amount"] == 25
    assert admin.do(f"/coupon/delete/{coupon['id']}") == 1
    assert admin.data("/coupon/list", name=coupon["name"])["total"] == 0


def test_coupon_with_product_and_category_scope(admin, product):
    by_product = admin.new_coupon(use_type=2, productRelationList=product_scope(product))
    by_category = admin.new_coupon(use_type=1, productCategoryRelationList=category_scope(product))
    item = admin.data(f"/coupon/{by_product['id']}")
    assert [r["productId"] for r in item["productRelationList"]] == [product["id"]]
    item = admin.data(f"/coupon/{by_category['id']}")
    assert [r["productCategoryId"] for r in item["productCategoryRelationList"]] == [product["productCategoryId"]]
    assert admin.do(f"/coupon/update/{by_category['id']}", json=item) == 1
    for coupon in (by_product, by_category):
        admin.do(f"/coupon/delete/{coupon['id']}")


def test_member_collects_coupon(admin, member):
    coupon = admin.new_coupon(publishCount=5)
    collect(member, coupon)
    item = admin.data(f"/coupon/{coupon['id']}")
    assert (item["count"], item["receiveCount"]) == (4, 1)
    assert ids(member.data("/member/coupon/list", useStatus=0)) == [coupon["id"]]
    assert ids(member.data("/member/coupon/list")) == [coupon["id"]]
    assert member.data("/member/coupon/list", useStatus=1) == []
    rows = member.data("/member/coupon/listHistory", useStatus=0)
    assert [r["couponId"] for r in rows] == [coupon["id"]] and rows[0]["couponCode"]
    assert member.data("/member/coupon/listHistory", useStatus=1) == []
    assert [h["useStatus"] for h in history(admin, coupon)] == [0]


def test_coupon_per_member_limit(admin, member):
    coupon = admin.new_coupon()
    collect(member, coupon)
    failed(member.post(f"/member/coupon/add/{coupon['id']}"))


def test_coupon_runs_out(http, admin, member):
    coupon = admin.new_coupon(publishCount=1)
    collect(member, coupon)
    failed(register_member(http).post(f"/member/coupon/add/{coupon['id']}"))


def test_coupon_not_yet_collectable(admin, member):
    coupon = admin.new_coupon(enableTime="2089-01-01T00:00:00+08:00")
    failed(member.post(f"/member/coupon/add/{coupon['id']}"))


def test_coupon_missing(member):
    failed(member.post("/member/coupon/add/999999999"))


def test_coupons_usable_for_cart(admin, member):
    product = admin.new_product(skus=((100, 10, None),))
    low, high = admin.new_coupon(min_point=50), admin.new_coupon(min_point=500)
    collect(member, low)
    collect(member, high)
    member.add_to_cart(product)
    assert [r["couponId"] for r in member.data("/member/coupon/list/cart/1")] == [low["id"]]
    assert [r["couponId"] for r in member.data("/member/coupon/list/cart/0")] == [high["id"]]


def test_coupons_listed_for_product(anon, admin, member, product):
    specific = admin.new_coupon(use_type=2, productRelationList=product_scope(product))
    everything = admin.new_coupon()
    other = admin.new_product()
    try:
        on_product = ids(member.data(f"/member/coupon/listByProduct/{product['id']}"))
        assert specific["id"] in on_product and everything["id"] in on_product
        assert specific["id"] not in ids(member.data(f"/member/coupon/listByProduct/{other['id']}"))
        detail = anon["portal"].data(f"/product/detail/{product['id']}")
        assert specific["id"] in ids(detail["couponList"])
    finally:
        admin.do(f"/coupon/delete/{specific['id']}")
        admin.do(f"/coupon/delete/{everything['id']}")


def test_order_with_coupon_marks_it_used_and_cancel_returns_it(admin, member):
    product = admin.new_product(skus=((100, 10, None),))
    coupon = admin.new_coupon(amount=10)
    collect(member, coupon)
    order = member.place_order(product, couponId=coupon["id"])
    assert (order["couponAmount"], order["payAmount"]) == (10, 90)
    assert [h["useStatus"] for h in history(admin, coupon)] == [1]
    assert ids(member.data("/member/coupon/list", useStatus=1)) == [coupon["id"]]
    member.do("/order/cancelUserOrder", params={"orderId": order["id"]})
    assert [h["useStatus"] for h in history(admin, coupon)] == [0]


@pytest.mark.parametrize("scope", ["product", "category"])
def test_scoped_coupon_discounts_only_matching_lines(admin, member, scope):
    inside, outside = admin.new_product(), admin.new_product()
    if scope == "product":
        coupon = admin.new_coupon(use_type=2, productRelationList=product_scope(inside))
    else:
        coupon = admin.new_coupon(use_type=1, productCategoryRelationList=category_scope(inside))
    collect(member, coupon)
    lines = [member.add_to_cart(inside), member.add_to_cart(outside)]
    result = ok(member.order_from(ids(lines), couponId=coupon["id"]))
    amounts = {i["productId"]: i["couponAmount"] for i in result["orderItemList"]}
    assert amounts == {inside["id"]: 10, outside["id"]: 0}
    assert result["order"]["payAmount"] == 190


def test_order_refuses_unusable_coupon(admin, member, product):
    coupon = admin.new_coupon(min_point=100000)
    collect(member, coupon)
    item = member.add_to_cart(product)
    failed(member.order_from([item["id"]], couponId=coupon["id"]))
    assert ids(member.cart()) == [item["id"]]
    assert admin.sku(product)["lockStock"] == 0


def test_order_refuses_uncollected_coupon(admin, member, product):
    coupon = admin.new_coupon()
    item = member.add_to_cart(product)
    failed(member.order_from([item["id"]], couponId=coupon["id"]))
    admin.do(f"/coupon/delete/{coupon['id']}")


@pytest.mark.quirk
def test_points_cannot_be_used_by_a_member_who_never_had_any(member, product):
    item = member.add_to_cart(product)
    rejected(member.order_from([item["id"]], useIntegration=100))
