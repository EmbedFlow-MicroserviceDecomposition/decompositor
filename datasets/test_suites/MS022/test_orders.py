"""Order lifecycle: confirm, submit, pay, deliver, receive, cancel, close, delete."""
import pytest

from conftest import ASYNC_TIMEOUT, failed, ok, poll, register_member, rejected

UNPAID, PAID, SHIPPED, COMPLETED, CLOSED = 0, 1, 2, 3, 4


def stock(admin, product):
    sku = admin.sku(product)
    return sku["stock"], sku["lockStock"]


def ship(admin, order_id, sn="SF001"):
    return admin.do("/order/update/delivery", json=[
        {"orderId": order_id, "deliveryCompany": "SF", "deliverySn": sn}])


def refuse_delivery(admin, order_id):
    failed(admin.post("/order/update/delivery", json=[
        {"orderId": order_id, "deliveryCompany": "SF", "deliverySn": "SF001"}]))


def cart_ids(member):
    return [c["id"] for c in member.cart()]


def test_confirm_order_amounts(member, admin):
    product = admin.new_product(skus=((100, 10, 70),), promotionType=1)
    address = member.new_address()
    item = member.add_to_cart(product, quantity=2)
    confirm = member.do("/order/generateConfirmOrder", json=[item["id"]])
    amounts = confirm["calcAmount"]
    assert (amounts["totalAmount"], amounts["promotionAmount"], amounts["payAmount"]) == (200, 60, 140)
    assert [a["id"] for a in confirm["memberReceiveAddressList"]] == [address["id"]]
    assert [c["id"] for c in confirm["cartPromotionItemList"]] == [item["id"]]
    assert confirm["integrationConsumeSetting"]


def test_submit_order(member, admin):
    product = admin.new_product(skus=((100, 10, 70),), promotionType=1)
    address = member.new_address()
    item = member.add_to_cart(product, quantity=2)
    result = ok(member.order_from([item["id"]], address))
    order = result["order"]
    assert order["status"] == UNPAID and order["memberUsername"] == member.username
    assert (order["totalAmount"], order["promotionAmount"], order["payAmount"]) == (200, 60, 140)
    assert order["receiverName"] == address["name"] and order["orderSn"]
    assert [(i["productId"], i["productQuantity"]) for i in result["orderItemList"]] == [(product["id"], 2)]
    assert member.cart() == []
    assert stock(admin, product) == (10, 2)
    detail = member.order(order["id"])
    assert detail["orderSn"] == order["orderSn"] and len(detail["orderItemList"]) == 1


def test_submit_order_only_takes_selected_cart_lines(member, admin):
    a, b = admin.new_product(), admin.new_product()
    first, second = member.add_to_cart(a), member.add_to_cart(b)
    ok(member.order_from([first["id"]]))
    assert cart_ids(member) == [second["id"]]


def test_submit_order_without_address(member, product):
    item = member.add_to_cart(product)
    failed(member.post("/order/generateOrder", json={"cartIds": [item["id"]], "payType": 1}))
    assert cart_ids(member) == [item["id"]]


def test_submit_order_insufficient_stock(member, admin):
    product = admin.new_product(skus=((100, 2, None),))
    item = member.add_to_cart(product, quantity=3)
    failed(member.order_from([item["id"]]))
    assert stock(admin, product) == (2, 0)
    assert cart_ids(member) == [item["id"]]


def test_locked_stock_is_not_sold_twice(http, member, admin):
    product = admin.new_product(skus=((100, 3, None),))
    member.place_order(product, quantity=2)
    other = register_member(http)
    item = other.add_to_cart(product, quantity=2)
    failed(other.order_from([item["id"]]))
    assert stock(admin, product) == (3, 2)


def test_pay_order(member, admin):
    product = admin.new_product(skus=((100, 10, None),))
    order = member.place_order(product, quantity=3)
    assert member.pay(order["id"], pay_type=2) == 1
    detail = member.order(order["id"])
    assert detail["status"] == PAID and detail["payType"] == 2 and detail["paymentTime"]
    assert stock(admin, product) == (7, 0)


def test_full_delivery_flow(member, admin, product):
    order = member.place_order(product)
    member.pay(order["id"])
    assert ship(admin, order["id"]) == 1
    detail = admin.order(order["id"])
    assert (detail["status"], detail["deliveryCompany"], detail["deliverySn"]) == (SHIPPED, "SF", "SF001")
    assert detail["historyList"]
    member.do("/order/confirmReceiveOrder", params={"orderId": order["id"]})
    detail = member.order(order["id"])
    assert detail["status"] == COMPLETED and detail["confirmStatus"] == 1 and detail["receiveTime"]
    member.do("/order/deleteOrder", params={"orderId": order["id"]})
    assert member.data("/order/list", status=-1)["total"] == 0
    assert member.order(order["id"])["deleteStatus"] == 1


def test_unpaid_order_cannot_be_shipped(member, admin, product):
    order = member.place_order(product)
    refuse_delivery(admin, order["id"])
    assert member.order(order["id"])["status"] == UNPAID


@pytest.mark.quirk
def test_refused_delivery_still_writes_history(member, admin, product):
    order = member.place_order(product)
    refuse_delivery(admin, order["id"])
    assert [h["orderStatus"] for h in admin.order(order["id"])["historyList"]] == [SHIPPED]


def test_confirm_receipt_requires_shipment(member, product):
    order = member.place_order(product)
    member.pay(order["id"])
    failed(member.post("/order/confirmReceiveOrder", params={"orderId": order["id"]}))


def test_cannot_confirm_or_delete_another_members_order(http, member, admin, product):
    order = member.place_order(product)
    member.pay(order["id"])
    ship(admin, order["id"])
    other = register_member(http)
    failed(other.post("/order/confirmReceiveOrder", params={"orderId": order["id"]}))
    failed(other.post("/order/deleteOrder", params={"orderId": order["id"]}))
    assert member.order(order["id"])["status"] == SHIPPED


def test_open_order_cannot_be_deleted(member, product):
    order = member.place_order(product)
    failed(member.post("/order/deleteOrder", params={"orderId": order["id"]}))


def test_member_cancels_unpaid_order(member, admin):
    product = admin.new_product(skus=((100, 10, None),))
    order = member.place_order(product, quantity=2)
    member.do("/order/cancelUserOrder", params={"orderId": order["id"]})
    assert member.order(order["id"])["status"] == CLOSED
    assert stock(admin, product) == (10, 0)
    member.do("/order/deleteOrder", params={"orderId": order["id"]})
    assert member.data("/order/list", status=-1)["total"] == 0


def test_cancel_leaves_paid_order_alone(member, product):
    order = member.place_order(product)
    member.pay(order["id"])
    member.do("/order/cancelUserOrder", params={"orderId": order["id"]})
    assert member.order(order["id"])["status"] == PAID


def test_member_order_list_by_status(member, admin):
    paid = member.place_order(admin.new_product())
    member.pay(paid["id"])
    unpaid = member.place_order(admin.new_product())

    def ids(status):
        return [o["id"] for o in member.data("/order/list", status=status).get("list") or []]

    assert sorted(ids(-1)) == sorted([paid["id"], unpaid["id"]])
    assert ids(PAID) == [paid["id"]]
    assert ids(UNPAID) == [unpaid["id"]]
    assert ids(SHIPPED) == []
    page = member.data("/order/list", status=-1, pageSize=1, pageNum=2)
    assert page["total"] == 2 and page["totalPage"] == 2 and len(page["list"]) == 1


@pytest.mark.quirk
def test_member_order_list_requires_status(member):
    rejected(member.get("/order/list"))


@pytest.mark.quirk
def test_any_member_can_read_any_order(http, member, product):
    order = member.place_order(product)
    other = register_member(http)
    assert other.order(order["id"])["receiverPhone"] == order["receiverPhone"]


@pytest.mark.quirk
def test_any_member_can_mark_any_order_paid(http, member, product):
    order = member.place_order(product)
    register_member(http).pay(order["id"])
    assert member.order(order["id"])["status"] == PAID


@pytest.mark.quirk
def test_paying_a_cancelled_order_revives_it(member, admin):
    product = admin.new_product(skus=((100, 10, None),))
    order = member.place_order(product, quantity=2)
    member.do("/order/cancelUserOrder", params={"orderId": order["id"]})
    member.pay(order["id"])
    assert member.order(order["id"])["status"] == PAID
    assert stock(admin, product) == (8, -2)


# -- admin order management --------------------------------------------------------

def test_admin_finds_and_reads_orders(member, admin, product):
    order = member.place_order(product)
    name, sn = order["receiverName"], order["orderSn"]
    for params in ({"orderSn": sn}, {"receiverKeyword": name},
                   {"receiverKeyword": name, "status": 0, "sourceType": 1, "orderType": 0},
                   {"orderSn": sn, "createTime": member.order(order["id"])["createTime"][:4]}):
        rows = admin.data("/order/list", **params)["list"]
        assert [r["id"] for r in rows] == [order["id"]], params
    assert admin.data("/order/list", orderSn=sn, status=3)["total"] == 0
    detail = admin.order(order["id"])
    assert [i["productName"] for i in detail["orderItemList"]] == [product["name"]]


def test_admin_edits_receiver_money_and_note(member, admin, product):
    order = member.place_order(product)
    oid = order["id"]
    assert admin.do("/order/update/receiverInfo", json={
        "orderId": oid, "receiverName": "new name", "receiverPhone": "123", "receiverPostCode": "1",
        "receiverDetailAddress": "d", "receiverProvince": "p", "receiverCity": "c2", "receiverRegion": "r",
        "status": 0}) == 1
    assert admin.do("/order/update/moneyInfo", json={
        "orderId": oid, "freightAmount": 7, "discountAmount": 3, "status": 0}) == 1
    assert admin.do("/order/update/note", params={"id": oid, "note": "careful", "status": 0}) == 1
    detail = admin.order(oid)
    assert (detail["receiverName"], detail["receiverCity"]) == ("new name", "c2")
    assert (detail["freightAmount"], detail["discountAmount"], detail["note"]) == (7, 3, "careful")
    assert len(detail["historyList"]) == 3


def test_admin_closes_and_deletes_order(member, admin, product):
    order = member.place_order(product)
    assert admin.do("/order/update/close", params={"ids": [order["id"]], "note": "no"}) == 1
    assert member.order(order["id"])["status"] == CLOSED
    assert admin.do("/order/delete", params={"ids": [order["id"]]}) == 1
    assert admin.data("/order/list", orderSn=order["orderSn"])["total"] == 0
    assert member.data("/order/list", status=-1)["total"] == 0


@pytest.mark.quirk
def test_admin_close_keeps_stock_locked(member, admin):
    product = admin.new_product(skus=((100, 10, None),))
    order = member.place_order(product, quantity=2)
    admin.do("/order/update/close", params={"ids": [order["id"]], "note": "no"})
    assert stock(admin, product) == (10, 2)


def test_order_settings_roundtrip(admin):
    setting = admin.data("/orderSetting/1")
    changed = dict(setting, flashOrderOvertime=setting["flashOrderOvertime"] + 1)
    assert admin.do("/orderSetting/update/1", json=changed) == 1
    try:
        assert admin.data("/orderSetting/1")["flashOrderOvertime"] == changed["flashOrderOvertime"]
    finally:
        admin.do("/orderSetting/update/1", json=setting)


# -- timeouts ------------------------------------------------------------------------

def test_timed_out_orders_can_be_swept(member, admin, order_timeout):
    product = admin.new_product(skus=((100, 10, None),))
    order = member.place_order(product, quantity=2)
    paid = member.place_order(admin.new_product())
    member.pay(paid["id"])
    admin.do("/orderSetting/update/1", json=dict(order_timeout, normalOrderOvertime=0))
    try:
        def swept():
            member.post("/order/cancelTimeOutOrder")
            return member.order(order["id"])["status"] == CLOSED
        poll(swept, timeout=20, what="the sweep to close the order")
    finally:
        admin.do("/orderSetting/update/1", json=order_timeout)
    assert member.order(paid["id"])["status"] == PAID
    assert stock(admin, product) == (10, 0)


@pytest.mark.slow
def test_unpaid_order_is_cancelled_after_the_timeout(member, admin):
    product = admin.new_product(skus=((100, 10, None),))
    order = member.place_order(product, quantity=2)
    member.do("/order/cancelOrder", params={"orderId": order["id"]})  # queues, does not cancel
    assert member.order(order["id"])["status"] == UNPAID
    poll(lambda: member.order(order["id"])["status"] == CLOSED, timeout=ASYNC_TIMEOUT, interval=3,
         what="delayed cancellation")
    poll(lambda: stock(admin, product) == (10, 0), what="stock release")
