"""Promotions: backoffice CRUD, verifying a coupon code, and usage counting."""
import pytest

from conftest import unique
from purchase_support import (Patient, UNKNOWN_ID, brand, create_product, create_promotion, product,  # noqa: F401
                              promotion_body, put_body)

BO = "/promotion/backoffice/promotions"
VERIFY = "/promotion/backoffice/promotions/verify"
STORE_VERIFY = "/promotion/storefront/promotions/verify"


def _get(admin, promo_id):
    return admin.ok(f"{BO}/{promo_id}")


def _verify(client, code, price, product_ids, path=VERIFY):
    return client.post(path, json={"couponCode": code, "orderPrice": price, "productIds": product_ids})



@pytest.fixture
def admin(admin):
    # Retries while the shop answers with server errors; quirk tests use admin.raw.
    return Patient(admin)

def test_create_promotion_returns_its_terms(admin, product):
    body = promotion_body([product["id"]], usageType="LIMITED", usageLimit=3, discountPercentage=15,
                          minimumOrderPurchaseAmount=50)
    r = admin.post(BO, json=body)
    assert r.status_code == 201
    p = r.json()
    for key in ["name", "slug", "description", "couponCode", "applyTo", "usageType", "usageLimit",
                "discountType", "discountPercentage", "minimumOrderPurchaseAmount"]:
        assert p[key] == body[key], key
    assert p["usageCount"] == 0
    assert p["isActive"] is True
    assert p["startDate"].startswith("2020-01-01") and p["endDate"].startswith("2099-12-31")


def test_get_promotion_lists_applicable_products(admin, product):
    promo = create_promotion(admin, [product["id"]])
    detail = _get(admin, promo["id"])
    assert detail["couponCode"] == promo["couponCode"]
    assert [(x["id"], x["name"], x["price"]) for x in detail["products"]] == [
        (product["id"], product["name"], product["price"])]


def test_get_brand_promotion_lists_brands(admin, brand):
    promo = create_promotion(admin, applyTo="BRAND", brandIds=[brand["id"]])
    detail = _get(admin, promo["id"])
    assert [(b["id"], b["name"]) for b in detail["brands"]] == [(brand["id"], brand["name"])]
    assert detail["products"] is None


def test_get_unknown_promotion_is_not_found(admin):
    assert admin.get(f"{BO}/{UNKNOWN_ID}").status_code == 404


def test_list_filters_by_name_and_code(admin, product):
    promo = create_promotion(admin, [product["id"]])
    by_name = admin.ok(BO, params={"promotionName": promo["name"]})
    assert [p["id"] for p in by_name["promotionDetailVmList"]] == [promo["id"]]
    assert by_name["totalElements"] == 1
    by_code = admin.ok(BO, params={"couponCode": promo["couponCode"].lower()})
    assert [p["id"] for p in by_code["promotionDetailVmList"]] == [promo["id"]]


def test_list_with_no_match_is_empty(admin):
    page = admin.ok(BO, params={"promotionName": unique("nothing"), "pageSize": 7})
    assert page["promotionDetailVmList"] == []
    assert page["totalElements"] == 0
    assert page["pageSize"] == 7


def test_verify_percentage_promotion(admin, product):
    promo = create_promotion(admin, [product["id"]], discountPercentage=20, minimumOrderPurchaseAmount=10)
    r = _verify(admin, promo["couponCode"], 100, [product["id"]])
    assert r.status_code == 200
    assert r.json() == {"isValid": True, "productId": product["id"], "couponCode": promo["couponCode"],
                        "discountType": "PERCENTAGE", "discountValue": 20}


def test_verify_fixed_promotion(admin, product):
    promo = create_promotion(admin, [product["id"]], discountType="FIXED", discountAmount=7, discountPercentage=0)
    r = _verify(admin, promo["couponCode"], 30, [product["id"]])
    assert r.status_code == 200
    assert (r.json()["discountType"], r.json()["discountValue"]) == ("FIXED", 7)


def test_verify_applies_to_cheapest_eligible_product(admin, brand):
    dear = create_product(admin, price=30, brand_id=brand["id"])
    cheap = create_product(admin, price=20, brand_id=brand["id"])
    other = create_product(admin, price=5, brand_id=brand["id"])
    promo = create_promotion(admin, [dear["id"], cheap["id"]])
    r = _verify(admin, promo["couponCode"], 100, [dear["id"], cheap["id"], other["id"]])
    assert r.status_code == 200
    assert r.json()["productId"] == cheap["id"]


def test_verify_brand_promotion(admin, brand, product):
    promo = create_promotion(admin, applyTo="BRAND", brandIds=[brand["id"]], discountType="FIXED",
                             discountAmount=5, discountPercentage=0)
    r = _verify(admin, promo["couponCode"], 10, [product["id"]])
    assert r.status_code == 200
    assert r.json()["productId"] == product["id"]


@pytest.mark.parametrize("price", [49, 0])
def test_verify_below_minimum_order_is_rejected(admin, product, price):
    promo = create_promotion(admin, [product["id"]], minimumOrderPurchaseAmount=50)
    assert _verify(admin, promo["couponCode"], price, [product["id"]]).status_code == 400


def test_verify_for_products_outside_promotion_is_not_found(admin, brand, product):
    other = create_product(admin, price=1, brand_id=brand["id"])
    promo = create_promotion(admin, [product["id"]])
    assert _verify(admin, promo["couponCode"], 100, [other["id"]]).status_code == 404


def test_verify_unknown_code_is_not_found(admin, product):
    assert _verify(admin, unique("NOCODE"), 100, [product["id"]]).status_code == 404


def test_verify_inactive_promotion_is_not_found(admin, product):
    promo = create_promotion(admin, [product["id"]], active=False)
    assert promo["isActive"] is False
    assert _verify(admin, promo["couponCode"], 100, [product["id"]]).status_code == 404


@pytest.mark.quirk
def test_verify_ignores_promotion_dates(admin, product):
    promo = create_promotion(admin, [product["id"]], startDate="2010-01-01", endDate="2010-12-31")
    r = _verify(admin, promo["couponCode"], 100, [product["id"]])
    assert r.status_code == 200
    assert r.json()["isValid"] is True


def test_storefront_verify_for_admin(admin, product):
    promo = create_promotion(admin, [product["id"]])
    r = _verify(admin, promo["couponCode"], 100, [product["id"]], path=STORE_VERIFY)
    assert r.status_code == 200
    assert r.json()["productId"] == product["id"]


def test_storefront_verify_needs_login(anonymous, admin, product):
    promo = create_promotion(admin, [product["id"]])
    r = _verify(anonymous, promo["couponCode"], 100, [product["id"]], path=STORE_VERIFY)
    assert r.status_code in (401, 403)


@pytest.mark.quirk
def test_storefront_verify_fails_for_customer(customer, admin, product):
    # The customer's token is forwarded to an administrator-only product lookup.
    promo = create_promotion(admin, [product["id"]])
    assert _verify(customer, promo["couponCode"], 100, [product["id"]], path=STORE_VERIFY).status_code == 500


@pytest.mark.parametrize("who,path", [("admin", f"{BO}/updateUsage"),
                                      ("customer", "/promotion/storefront/promotions/updateUsage")])
def test_update_usage_counts_each_line(request, admin, product, who, path):
    promo = create_promotion(admin, [product["id"]])
    client = request.getfixturevalue(who)
    line = {"promotionCode": promo["couponCode"], "productId": product["id"], "orderId": 1}
    r = client.post(path, json=[line, {**line, "orderId": 2}])
    assert r.status_code == 200
    assert _get(admin, promo["id"])["usageCount"] == 2


def test_update_usage_of_unknown_code_is_not_found(admin, product):
    r = admin.post(f"{BO}/updateUsage", json=[{"promotionCode": unique("NOCODE"), "productId": product["id"],
                                               "orderId": 1}])
    assert r.status_code == 404


def test_limited_promotion_is_exhausted_after_limit(admin, product):
    promo = create_promotion(admin, [product["id"]], usageType="LIMITED", usageLimit=2)
    line = {"promotionCode": promo["couponCode"], "productId": product["id"], "orderId": 1}
    admin.post(f"{BO}/updateUsage", json=[line])
    assert _verify(admin, promo["couponCode"], 100, [product["id"]]).status_code == 200
    admin.post(f"{BO}/updateUsage", json=[line])
    assert _verify(admin, promo["couponCode"], 100, [product["id"]]).status_code == 400


@pytest.mark.quirk
def test_update_usage_is_not_capped_by_limit(admin, product):
    promo = create_promotion(admin, [product["id"]], usageType="LIMITED", usageLimit=1)
    line = {"promotionCode": promo["couponCode"], "productId": product["id"], "orderId": 1}
    for _ in range(3):
        assert admin.post(f"{BO}/updateUsage", json=[line]).status_code == 200
    assert _get(admin, promo["id"])["usageCount"] == 3


def test_delete_unused_promotion(admin, product):
    promo = create_promotion(admin, [product["id"]])
    assert admin.delete(f"{BO}/{promo['id']}").status_code == 200
    assert admin.get(f"{BO}/{promo['id']}").status_code == 404
    assert _verify(admin, promo["couponCode"], 100, [product["id"]]).status_code == 404


def test_delete_used_promotion_is_rejected(admin, product):
    promo = create_promotion(admin, [product["id"]])
    admin.post(f"{BO}/updateUsage", json=[{"promotionCode": promo["couponCode"], "productId": product["id"],
                                           "orderId": 1}])
    assert admin.delete(f"{BO}/{promo['id']}").status_code == 400
    assert _get(admin, promo["id"])["usageCount"] == 1


def test_update_promotion_changes_terms(admin, product):
    promo = _get(admin, create_promotion(admin, [product["id"]])["id"])
    r = admin.put(BO, json=put_body(promo, name=f"{promo['name']} v2", discountType="FIXED", discountAmount=9))
    assert r.status_code == 200
    assert (r.json()["name"], r.json()["discountType"], r.json()["discountAmount"]) == (
        f"{promo['name']} v2", "FIXED", 9)
    verified = _verify(admin, promo["couponCode"], 100, [product["id"]]).json()
    assert (verified["discountType"], verified["discountValue"]) == ("FIXED", 9)


def test_deactivating_promotion_disables_code(admin, product):
    promo = _get(admin, create_promotion(admin, [product["id"]])["id"])
    r = admin.put(BO, json=put_body(promo, isActive=False))
    assert r.status_code == 200
    assert r.json()["isActive"] is False
    assert _verify(admin, promo["couponCode"], 100, [product["id"]]).status_code == 404


def test_update_unknown_promotion_is_not_found(admin, product):
    promo = _get(admin, create_promotion(admin, [product["id"]])["id"])
    assert admin.put(BO, json=put_body(promo, id=UNKNOWN_ID)).status_code == 404


@pytest.mark.parametrize("fields", [
    {"discountPercentage": 101},
    {"usageType": "LIMITED", "usageLimit": 0},
    {"discountType": "FIXED", "discountAmount": 0},
    {"discountType": "PERCENTAGE", "discountPercentage": 0},
    {"productIds": []},
    {"startDate": "2030-01-01", "endDate": "2029-01-01"},
    {"slug": ""},
    {"couponCode": ""},
    {"startDate": None},
    {"endDate": None},
], ids=["pct-over-100", "limited-zero", "fixed-zero", "pct-zero", "no-products", "end-before-start",
        "blank-slug", "blank-code", "no-start", "no-end"])
def test_create_rejects_invalid_promotion(admin, product, fields):
    body = promotion_body([product["id"]], **fields)
    assert admin.post(BO, json=body).status_code == 400
    assert admin.ok(BO, params={"promotionName": body["name"]})["totalElements"] == 0


@pytest.mark.quirk
def test_create_without_target_is_server_error(admin, product):
    body = promotion_body([product["id"]], applyTo=None)
    assert admin.raw.post(BO, json=body).status_code == 500
    assert admin.ok(BO, params={"promotionName": body["name"]})["totalElements"] == 0


def test_create_rejects_code_or_slug_of_active_promotion(admin, product):
    promo = create_promotion(admin, [product["id"]])
    same_code = promotion_body([product["id"]], couponCode=promo["couponCode"])
    same_slug = promotion_body([product["id"]], slug=promo["slug"])
    assert admin.post(BO, json=same_code).status_code == 400
    assert admin.post(BO, json=same_slug).status_code == 400


def test_code_of_inactive_promotion_can_be_reused(admin, product):
    old = create_promotion(admin, [product["id"]], active=False)
    new = create_promotion(admin, [product["id"]], couponCode=old["couponCode"], discountPercentage=30)
    r = _verify(admin, old["couponCode"], 100, [product["id"]])
    assert r.status_code == 200
    assert r.json()["discountValue"] == 30
    assert new["id"] != old["id"]


@pytest.mark.quirk
def test_create_ignores_is_active_key(admin, product):
    # The create endpoint reads the flag from "active"; "isActive" is silently ignored.
    body = promotion_body([product["id"]])
    del body["active"]
    body["isActive"] = True
    r = admin.post(BO, json=body)
    assert r.status_code == 201
    assert r.json()["isActive"] is False


@pytest.mark.parametrize("method,path", [("GET", BO), ("POST", BO), ("PUT", BO), ("GET", f"{BO}/1"),
                                         ("DELETE", f"{BO}/{UNKNOWN_ID}"), ("POST", VERIFY),
                                         ("POST", f"{BO}/updateUsage")])
def test_backoffice_promotions_need_admin(customer, anonymous, method, path):
    kw = {} if method in ("GET", "DELETE") else {"json": {}}
    assert customer.request(method, path, **kw).status_code == 403
    # Unauthenticated reads get 401; unauthenticated writes are refused with 401 or 403.
    expected = {401} if method == "GET" else {401, 403}
    assert anonymous.request(method, path, **kw).status_code in expected


def test_storefront_update_usage_needs_login(anonymous, admin, product):
    promo = create_promotion(admin, [product["id"]])
    r = anonymous.post("/promotion/storefront/promotions/updateUsage",
                       json=[{"promotionCode": promo["couponCode"], "productId": product["id"], "orderId": 1}])
    assert r.status_code in (401, 403)
    assert _get(admin, promo["id"])["usageCount"] == 0
