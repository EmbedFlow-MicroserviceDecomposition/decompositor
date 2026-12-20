"""Return requests from the member through to the admin's decision, and return reasons."""
import pytest

from conftest import failed, token_word


def apply_for_return(member, admin):
    product = admin.new_product()
    order = member.place_order(product)
    member.pay(order["id"])
    who = token_word()
    body = {"orderId": order["id"], "productId": product["id"], "orderSn": order["orderSn"],
            "memberUsername": member.username, "returnName": who, "returnPhone": "123",
            "productName": product["name"], "productCount": 1, "productPrice": 100,
            "productRealPrice": 100, "reason": "broken", "description": "d", "proofPics": ""}
    assert member.do("/returnApply/create", json=body) == 1
    row = admin.find("/returnApply/list", "returnName", who, receiverKeyword=who)
    return order, who, row["id"]


def decide(admin, apply_id, status, **fields):
    return admin.do(f"/returnApply/update/status/{apply_id}", json=dict(status=status, **fields))


def test_return_request_is_listed_and_readable(member, admin):
    order, who, apply_id = apply_for_return(member, admin)
    detail = admin.data(f"/returnApply/{apply_id}")
    assert (detail["status"], detail["orderSn"], detail["reason"]) == (0, order["orderSn"], "broken")
    assert [r["returnName"] for r in admin.data("/returnApply/list", id=apply_id, status=0)["list"]] == [who]


def test_return_approve_then_receive(member, admin):
    _, who, apply_id = apply_for_return(member, admin)
    address = admin.data("/companyAddress/list")[0]
    assert decide(admin, apply_id, 1, returnAmount=90, companyAddressId=address["id"],
                  handleMan=who, handleNote="send it") == 1
    detail = admin.data(f"/returnApply/{apply_id}")
    assert (detail["status"], detail["returnAmount"], detail["handleMan"]) == (1, 90, who)
    assert detail["companyAddress"]["id"] == address["id"] and detail["handleTime"]
    rows = admin.data("/returnApply/list", handleMan=who, createTime=detail["createTime"][:4])["list"]
    assert [r["id"] for r in rows] == [apply_id]
    assert decide(admin, apply_id, 2, receiveMan="warehouse", receiveNote="got it") == 1
    detail = admin.data(f"/returnApply/{apply_id}")
    assert (detail["status"], detail["receiveMan"]) == (2, "warehouse")
    failed(admin.post("/returnApply/delete", params={"ids": [apply_id]}))


def test_return_reject_then_delete(member, admin):
    _, who, apply_id = apply_for_return(member, admin)
    assert decide(admin, apply_id, 3, handleMan="boss", handleNote="no") == 1
    assert admin.data(f"/returnApply/{apply_id}")["status"] == 3
    assert admin.do("/returnApply/delete", params={"ids": [apply_id]}) == 1
    assert admin.data("/returnApply/list", receiverKeyword=who)["total"] == 0


def test_return_unknown_status_changes_nothing(member, admin):
    _, _, apply_id = apply_for_return(member, admin)
    failed(admin.post(f"/returnApply/update/status/{apply_id}", json={"status": 9}))
    assert admin.data(f"/returnApply/{apply_id}")["status"] == 0


@pytest.mark.quirk
def test_return_request_is_not_checked_against_the_order(member, admin):
    who = token_word()
    assert member.do("/returnApply/create", json={"orderId": 999999999, "returnName": who}) == 1
    assert admin.data("/returnApply/list", receiverKeyword=who)["total"] == 1


def test_return_reason_crud(admin):
    name = token_word()
    assert admin.do("/returnReason/create", json={"name": name, "sort": 0, "status": 1}) == 1
    row = admin.find("/returnReason/list", "name", name)
    assert admin.data(f"/returnReason/{row['id']}")["name"] == name
    renamed = token_word()
    assert admin.do(f"/returnReason/update/{row['id']}", json=dict(row, name=renamed)) == 1
    assert admin.data(f"/returnReason/{row['id']}")["name"] == renamed
    assert admin.do("/returnReason/update/status", params={"ids": [row["id"]], "status": 0}) == 1
    assert admin.data(f"/returnReason/{row['id']}")["status"] == 0
    failed(admin.post("/returnReason/update/status", params={"ids": [row["id"]], "status": 7}))
    assert admin.do("/returnReason/delete", params={"ids": [row["id"]]}) == 1
    assert admin.data(f"/returnReason/{row['id']}") is None
