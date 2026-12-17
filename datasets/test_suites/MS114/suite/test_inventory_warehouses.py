"""Inventory: warehouses CRUD and stock operations."""
import pytest

from conftest import unique
from purchase_support import UNKNOWN_ID, Patient, brand, create_warehouse, product, warehouse_body  # noqa: F401

WH = "/inventory/backoffice/warehouses"
STOCKS = "/inventory/backoffice/stocks"
ADDRESS_FIELDS = ["name", "contactName", "phone", "addressLine1", "addressLine2", "city", "zipCode",
                  "districtId", "stateOrProvinceId", "countryId"]



@pytest.fixture
def admin(admin):
    # Retries while the shop answers with server errors; quirk tests use admin.raw.
    return Patient(admin)

def test_create_warehouse_returns_id_and_name(admin):
    body = warehouse_body()
    r = admin.post(WH, json=body)
    assert r.status_code == 201
    assert r.json()["name"] == body["name"]
    assert isinstance(r.json()["id"], int)


def test_warehouse_detail_includes_address(admin):
    wh = create_warehouse(admin)
    detail = admin.ok(f"{WH}/{wh['id']}")
    assert {k: detail[k] for k in ADDRESS_FIELDS} == {k: wh[k] for k in ADDRESS_FIELDS}


def test_warehouse_appears_in_list(admin):
    wh = create_warehouse(admin)
    assert {"id": wh["id"], "name": wh["name"]} in admin.ok(WH)


def test_warehouse_paging_shape(admin):
    create_warehouse(admin)
    page = admin.ok(f"{WH}/paging", params={"pageNo": 0, "pageSize": 1})
    assert page["pageNo"] == 0 and page["pageSize"] == 1
    assert len(page["warehouseContent"]) == 1
    assert page["totalElements"] >= 1
    assert page["isLast"] == (page["totalPages"] <= 1)


def test_update_warehouse_changes_name_and_address(admin):
    wh = create_warehouse(admin)
    new = warehouse_body(city="Da Nang", contactName="Carol", zipCode="55000", districtId=2)
    r = admin.put(f"{WH}/{wh['id']}", json=new)
    assert r.status_code == 204
    detail = admin.ok(f"{WH}/{wh['id']}")
    assert {k: detail[k] for k in ADDRESS_FIELDS} == {k: new[k] for k in ADDRESS_FIELDS}
    assert {"id": wh["id"], "name": new["name"]} in admin.ok(WH)


def test_update_warehouse_keeping_its_own_name(admin):
    wh = create_warehouse(admin)
    body = {**warehouse_body(name=wh["name"]), "city": "Hue"}
    assert admin.put(f"{WH}/{wh['id']}", json=body).status_code == 204
    assert admin.ok(f"{WH}/{wh['id']}")["city"] == "Hue"


def test_duplicate_warehouse_name_is_rejected(admin):
    first = create_warehouse(admin)
    second = create_warehouse(admin)
    assert admin.post(WH, json=warehouse_body(name=first["name"])).status_code == 400
    assert admin.put(f"{WH}/{second['id']}", json=warehouse_body(name=first["name"])).status_code == 400
    assert admin.ok(f"{WH}/{second['id']}")["name"] == second["name"]


@pytest.mark.parametrize("fields", [{"name": ""}, {"districtId": None}, {"stateOrProvinceId": None},
                                    {"countryId": None}, {"phone": "1" * 26}, {"zipCode": "9" * 26}],
                         ids=["blank-name", "no-district", "no-state", "no-country", "long-phone", "long-zip"])
def test_invalid_warehouse_is_rejected(admin, fields):
    body = warehouse_body(**fields)
    assert admin.post(WH, json=body).status_code == 400
    assert all(w["name"] != body["name"] for w in admin.ok(WH))


def test_invalid_update_is_rejected(admin):
    wh = create_warehouse(admin)
    assert admin.put(f"{WH}/{wh['id']}", json=warehouse_body(countryId=None)).status_code == 400
    assert admin.ok(f"{WH}/{wh['id']}")["name"] == wh["name"]


@pytest.mark.parametrize("method", ["GET", "PUT", "DELETE"])
def test_unknown_warehouse_is_not_found(admin, method):
    kw = {"json": warehouse_body()} if method == "PUT" else {}
    assert admin.request(method, f"{WH}/{UNKNOWN_ID}", **kw).status_code == 404


def test_delete_warehouse(admin):
    wh = create_warehouse(admin)
    assert admin.delete(f"{WH}/{wh['id']}").status_code == 204
    assert admin.get(f"{WH}/{wh['id']}").status_code == 404
    assert all(w["id"] != wh["id"] for w in admin.ok(WH))
    # The name becomes free again.
    assert admin.post(WH, json=warehouse_body(name=wh["name"])).status_code == 201


@pytest.mark.parametrize("method,path", [("GET", WH), ("POST", WH), ("GET", f"{WH}/paging"),
                                         ("GET", f"{STOCKS}?warehouseId=1"), ("POST", STOCKS),
                                         ("PUT", STOCKS)])
def test_inventory_backoffice_needs_admin(customer, anonymous, method, path):
    kw = {} if method == "GET" else {"json": []}
    assert customer.request(method, path, **kw).status_code == 403
    # Unauthenticated reads get 401; unauthenticated writes are refused with 401 or 403.
    expected = {401} if method == "GET" else {401, 403}
    assert anonymous.request(method, path, **kw).status_code in expected


def test_new_warehouse_has_no_stock(admin):
    wh = create_warehouse(admin)
    assert admin.ok(STOCKS, params={"warehouseId": wh["id"]}) == []
    products = admin.ok(f"{WH}/{wh['id']}/products",
                        params={"productName": "", "productSku": "", "existStatus": "YES"})
    assert products == []


def test_stock_list_requires_warehouse(admin):
    assert admin.get(STOCKS).status_code == 400


@pytest.mark.quirk
def test_adding_product_to_warehouse_fails(admin, product):
    wh = create_warehouse(admin)
    r = admin.raw.post(STOCKS, json=[{"productId": product["id"], "warehouseId": wh["id"]}])
    assert r.status_code == 500
    assert admin.ok(STOCKS, params={"warehouseId": wh["id"]}) == []


@pytest.mark.quirk
@pytest.mark.parametrize("target", ["unknown-product", "unknown-warehouse"])
def test_adding_stock_for_unknown_target_is_server_error(admin, product, target):
    wh = create_warehouse(admin)
    body = {"unknown-product": {"productId": UNKNOWN_ID, "warehouseId": wh["id"]},
            "unknown-warehouse": {"productId": product["id"], "warehouseId": UNKNOWN_ID}}[target]
    assert admin.raw.post(STOCKS, json=[body]).status_code == 500


def test_adjusting_unknown_stock_is_ignored(admin):
    r = admin.put(STOCKS, json={"stockQuantityList": [{"stockId": UNKNOWN_ID, "quantity": 5, "note": "n"}]})
    assert r.status_code == 200


@pytest.mark.quirk
def test_stock_history_fails_for_existing_product(admin, product):
    wh = create_warehouse(admin)
    r = admin.raw.get(f"{STOCKS}/histories", params={"productId": product["id"], "warehouseId": wh["id"]})
    assert r.status_code == 500


@pytest.mark.quirk
@pytest.mark.parametrize("status", ["NO", "ALL"])
def test_warehouse_product_search_beyond_stocked_fails(admin, status):
    wh = create_warehouse(admin)
    r = admin.raw.get(f"{WH}/{wh['id']}/products",
                      params={"productName": "", "productSku": "", "existStatus": status})
    assert r.status_code == 500


def test_warehouse_product_search_requires_filters(admin):
    wh = create_warehouse(admin)
    assert admin.get(f"{WH}/{wh['id']}/products").status_code == 400
