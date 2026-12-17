"""Product ratings: posting requires a completed order of the product; listing, averages and backoffice.

No public API moves an order to COMPLETED, so no caller can post a rating; the positive posting
path is not reachable black-box and is not tested.
"""
import secrets

import pytest

RATINGS = "/rating/storefront/ratings"
BACKOFFICE = "/rating/backoffice/ratings"


def unrated_product_id():
    return 10**12 + secrets.randbelow(10**9)


def rating_body(product_id, star=5):
    return {"content": "Great phone", "star": star, "productId": product_id, "productName": "iPhone 15"}


def sample_product_id(anonymous):
    return anonymous.ok("/product/storefront/product/iphone-15")["id"]


def test_customer_without_completed_order_cannot_rate(customer, anonymous):
    r = customer.post(RATINGS, json=rating_body(sample_product_id(anonymous)))
    assert r.status_code == 403


def test_admin_without_completed_order_cannot_rate(admin, anonymous):
    assert admin.post(RATINGS, json=rating_body(sample_product_id(anonymous))).status_code == 403


def test_anonymous_cannot_rate(anonymous):
    assert anonymous.post(RATINGS, json=rating_body(sample_product_id(anonymous))).status_code in (401, 403)


def test_rejected_rating_is_not_stored(customer, anonymous):
    product_id = unrated_product_id()
    assert customer.post(RATINGS, json=rating_body(product_id, star=1)).status_code == 403
    listed = anonymous.ok(f"{RATINGS}/products/{product_id}")
    assert listed == {"ratingList": [], "totalElements": 0, "totalPages": 0}
    assert anonymous.ok(f"{RATINGS}/product/{product_id}/average-star") == 0.0


def test_ratings_of_unrated_product_are_empty(anonymous):
    listed = anonymous.ok(f"{RATINGS}/products/{unrated_product_id()}")
    assert listed == {"ratingList": [], "totalElements": 0, "totalPages": 0}


def test_ratings_paging_parameters(anonymous):
    listed = anonymous.ok(f"{RATINGS}/products/{unrated_product_id()}", params={"pageNo": 3, "pageSize": 2})
    assert listed == {"ratingList": [], "totalElements": 0, "totalPages": 0}


def test_ratings_list_shape_for_sample_product(anonymous):
    listed = anonymous.ok(f"{RATINGS}/products/{sample_product_id(anonymous)}", params={"pageSize": 5})
    assert set(listed) == {"ratingList", "totalElements", "totalPages"}
    assert len(listed["ratingList"]) <= 5
    assert listed["totalPages"] == -(-listed["totalElements"] // 5)


def test_average_star_of_unrated_product_is_zero(anonymous):
    r = anonymous.get(f"{RATINGS}/product/{unrated_product_id()}/average-star")
    assert r.status_code == 200
    assert r.json() == 0.0


@pytest.mark.quirk
def test_zero_page_size_is_a_server_error(anonymous):
    assert anonymous.get(f"{RATINGS}/products/1", params={"pageSize": 0}).status_code == 500


@pytest.mark.quirk
def test_rating_without_star_is_a_server_error(customer):
    assert customer.post(RATINGS, json={"productId": 1, "content": "x"}).status_code == 500


def test_backoffice_list_filtered_by_unknown_product_name(admin):
    listed = admin.ok(BACKOFFICE, params={"productName": f"no-such-{secrets.token_hex(6)}"})
    assert listed == {"ratingList": [], "totalElements": 0, "totalPages": 0}


def test_backoffice_list_filters_combine(admin):
    token = secrets.token_hex(6)
    listed = admin.ok(BACKOFFICE, params={"customerName": token, "message": token, "pageNo": 0, "pageSize": 3})
    assert listed["ratingList"] == [] and listed["totalElements"] == 0


def test_backoffice_list_default_page_size_is_five(admin):
    listed = admin.ok(BACKOFFICE)
    assert len(listed["ratingList"]) <= 5
    assert listed["totalPages"] == -(-listed["totalElements"] // 5)


def test_latest_ratings_respects_count(admin):
    assert len(admin.ok(f"{BACKOFFICE}/latest/3")) <= 3


@pytest.mark.parametrize("count", [0, -2])
def test_latest_ratings_with_non_positive_count_is_empty(admin, count):
    assert admin.ok(f"{BACKOFFICE}/latest/{count}") == []


def test_delete_unknown_rating_is_not_found(admin):
    r = admin.delete(f"{BACKOFFICE}/987654321")
    assert r.status_code == 404
    assert r.json()["detail"] == "RATING 987654321 is not found"


def test_backoffice_requires_admin(anonymous, customer):
    assert anonymous.get(BACKOFFICE).status_code == 401
    assert customer.get(BACKOFFICE).status_code == 403
    assert customer.get(f"{BACKOFFICE}/latest/3").status_code == 403
    assert customer.delete(f"{BACKOFFICE}/987654321").status_code == 403
    assert anonymous.delete(f"{BACKOFFICE}/987654321").status_code in (401, 403)
