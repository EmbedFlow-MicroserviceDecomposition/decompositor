"""Order reads: my-orders, completed-purchase check, backoffice list/latest/detail/CSV export, status update."""
import pytest

from conftest import unique
from purchase_support import DATE_RANGE, call, UNKNOWN_ID, brand, product  # noqa: F401

MY = "/order/storefront/orders/my-orders"
BO = "/order/backoffice/orders"


def test_my_orders_of_new_customer_is_empty(customer):
    assert customer.ok(MY, params={"productName": ""}) == []


def test_my_orders_filters_by_status(customer):
    assert customer.ok(MY, params={"productName": "anything", "orderStatus": "PAID"}) == []


def test_my_orders_requires_product_name(customer):
    assert customer.get(MY).status_code == 400


def test_my_orders_rejects_unknown_status(customer):
    assert customer.get(MY, params={"productName": "", "orderStatus": "BOGUS"}).status_code == 400


@pytest.mark.quirk
def test_my_orders_for_anonymous_is_server_error(anonymous):
    assert anonymous.get(MY, params={"productName": ""}).status_code == 500


def test_completed_check_is_false_without_orders(admin, product):
    r = call(admin, "GET", "/order/storefront/orders/completed", params={"productId": product["id"]})
    assert r.status_code == 200
    assert r.json() == {"isPresent": False}


def test_completed_check_requires_product(admin):
    assert admin.get("/order/storefront/orders/completed").status_code == 400


@pytest.mark.quirk
def test_completed_check_fails_for_customer(customer, product):
    # The check looks up product variations through an administrator-only route with the caller's token.
    r = customer.get("/order/storefront/orders/completed", params={"productId": product["id"]})
    assert r.status_code == 500


@pytest.mark.quirk
def test_payment_status_update_of_unknown_order_is_server_error(customer):
    r = customer.put("/order/storefront/orders/status",
                     json={"orderId": UNKNOWN_ID, "paymentId": 1, "paymentStatus": "COMPLETED"})
    assert r.status_code == 500


@pytest.mark.parametrize("method,path", [("GET", BO), ("GET", f"{BO}/latest/3"), ("GET", f"{BO}/1"),
                                         ("POST", f"{BO}/csv")])
def test_backoffice_orders_need_admin(customer, anonymous, method, path):
    kw = {"json": {"pageNo": 0, "pageSize": 5}} if method == "POST" else {"params": DATE_RANGE}
    assert customer.request(method, path, **kw).status_code == 403
    # Unauthenticated reads get 401; unauthenticated writes are refused with 401 or 403.
    expected = {401} if method == "GET" else {401, 403}
    assert anonymous.request(method, path, **kw).status_code in expected


def test_backoffice_list_with_no_match_is_empty(admin):
    r = admin.get(BO, params={**DATE_RANGE, "email": f"{unique('none')}@example.com", "pageSize": 5})
    assert r.status_code == 200
    assert r.json() == {"orderList": None, "totalElements": 0, "totalPages": 0}


def test_backoffice_list_combines_filters(admin):
    r = admin.get(BO, params={**DATE_RANGE, "productName": unique("nothing"), "orderStatus": "PAID",
                              "billingCountry": "Nowhere", "billingPhoneNumber": "000"})
    assert r.status_code == 200
    assert r.json()["totalElements"] == 0


def test_backoffice_list_rejects_unknown_status(admin):
    assert admin.get(BO, params={**DATE_RANGE, "orderStatus": "BOGUS"}).status_code == 400


def test_backoffice_list_rejects_date_without_time(admin):
    assert admin.get(BO, params={"createdFrom": "2020-01-01", "createdTo": "2030-01-01"}).status_code == 400


@pytest.mark.quirk
@pytest.mark.parametrize("params", [{}, {"createdFrom": DATE_RANGE["createdFrom"]},
                                    {"createdTo": DATE_RANGE["createdTo"]}])
def test_backoffice_list_without_full_date_range_is_server_error(admin, params):
    assert admin.get(BO, params=params).status_code == 500


@pytest.mark.parametrize("count", [0, -1])
def test_latest_orders_with_non_positive_count_is_empty(admin, count):
    assert admin.ok(f"{BO}/latest/{count}") == []


def test_latest_orders_returns_at_most_count(admin):
    orders = admin.ok(f"{BO}/latest/3")
    assert isinstance(orders, list) and len(orders) <= 3


def test_latest_orders_rejects_non_numeric_count(admin):
    assert admin.get(f"{BO}/latest/abc").status_code == 400


@pytest.mark.quirk
def test_unknown_order_detail_is_server_error(admin):
    assert admin.get(f"{BO}/{UNKNOWN_ID}").status_code == 500


def test_csv_export_with_no_match_has_only_header(admin):
    r = admin.post(f"{BO}/csv", json={**DATE_RANGE, "pageNo": 0, "pageSize": 5, "orderStatus": [],
                                      "productName": "", "email": f"{unique('none')}@example.com",
                                      "billingCountry": "", "billingPhoneNumber": ""})
    assert r.status_code == 200
    assert "attachment" in r.headers.get("content-disposition", "")
    lines = [line for line in r.text.splitlines() if line.strip()]
    assert lines == ["Id,Order status,Payment status,Email,Phone,Order total,Shipping status,Created on"]


@pytest.mark.quirk
def test_csv_export_without_filters_is_server_error(admin):
    assert admin.post(f"{BO}/csv", json={"pageNo": 0, "pageSize": 5}).status_code == 500
