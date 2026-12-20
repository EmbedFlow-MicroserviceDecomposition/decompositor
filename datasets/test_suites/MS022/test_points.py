"""Paying with loyalty points, using the seeded member who has a balance.

No endpoint grants points, so these tests spend the seed balance (100 per run) and skip
when it is exhausted; reset the database to restore it.
"""
import os

import pytest

from conftest import failed, login_member, ok

USERNAME = os.environ.get("POINTS_MEMBER_USERNAME", "test")
PASSWORD = os.environ.get("POINTS_MEMBER_PASSWORD", "123456")


@pytest.fixture
def rich(http):
    member = login_member(http, USERNAME, PASSWORD)
    if (member.info().get("integration") or 0) < 100:
        pytest.skip("seed member has no points left; reset the database")
    return member


@pytest.mark.parametrize("points", [10_000_000, 1], ids=["more-than-owned", "less-than-one-unit"])
def test_unusable_points_are_refused(rich, product, points):
    address = rich.new_address()
    item = rich.add_to_cart(product)
    failed(rich.order_from([item["id"]], address, useIntegration=points))
    rich.do("/cart/delete", params={"ids": [item["id"]]})
    rich.do(f"/member/address/delete/{address['id']}")


@pytest.mark.quirk
def test_points_are_spent_and_not_returned_on_cancel(rich, product):
    before = rich.info()["integration"]
    address = rich.new_address()
    item = rich.add_to_cart(product)
    order = ok(rich.order_from([item["id"]], address, useIntegration=100))["order"]
    assert (order["integrationAmount"], order["payAmount"]) == (1, 99)
    assert rich.info()["integration"] == before - 100
    rich.do("/order/cancelUserOrder", params={"orderId": order["id"]})
    assert rich.info()["integration"] == before - 100
    rich.do("/order/deleteOrder", params={"orderId": order["id"]})
    rich.do(f"/member/address/delete/{address['id']}")
