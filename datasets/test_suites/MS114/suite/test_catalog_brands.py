"""Product catalogue: brand administration and how brands appear on the storefront."""
import pytest

from conftest import unique

MISSING_ID = 999999999


def new_brand(admin, publish=True, **fields):
    body = {"name": unique("Brand"), "slug": unique("brand"), "isPublish": publish}
    body.update(fields)
    r = admin.post("/product/backoffice/brands", json=body)
    assert r.status_code == 201, f"create brand: {r.status_code}"
    return r.json()


def new_product(admin, brand_id=None, **fields):
    name = unique("Prod")
    body = {"name": name, "slug": name.lower(), "brandId": brand_id, "categoryIds": [], "sku": unique("sku"),
            "gtin": unique("gtin"), "price": 100.0, "isAllowedToOrder": True, "isPublished": True,
            "isFeatured": False, "isVisibleIndividually": True, "stockTrackingEnabled": False,
            "length": 2.0, "width": 1.0, "height": 1.0, "weight": 1.0, "dimensionUnit": "CM",
            "variations": [], "productOptionValues": [], "productOptionValueDisplays": [],
            "relatedProductIds": [], "productImageIds": []}
    body.update(fields)
    r = admin.post("/product/backoffice/products", json=body)
    assert r.status_code == 201, f"create product: {r.status_code}"
    return r.json()


def all_brand_pages(client, page_size=50):
    brands, page = [], 0
    while True:
        body = client.ok("/product/storefront/brands/paging", params={"pageNo": page, "pageSize": page_size})
        brands += body["brandContent"]
        if body["isLast"] or not body["brandContent"]:
            return brands
        page += 1


# ---------------------------------------------------------------- sample data on the storefront

def test_storefront_lists_sample_brands(anonymous):
    brands = {b["slug"]: b for b in anonymous.ok("/product/storefront/brands")}
    for name, slug in [("Apple", "apple"), ("Samsung", "samsung"), ("Dell", "dell"), ("LG", "lg")]:
        assert brands[slug]["name"] == name
        assert brands[slug]["isPublish"] is True
        assert isinstance(brands[slug]["id"], int)


def test_storefront_brand_name_filter_is_case_insensitive_substring(anonymous):
    brands = anonymous.ok("/product/storefront/brands", params={"brandName": "aPP"})
    assert "apple" in {b["slug"] for b in brands}
    assert all("app" in b["name"].lower() for b in brands)


def test_storefront_brand_filter_without_match_is_empty(anonymous):
    assert anonymous.ok("/product/storefront/brands", params={"brandName": unique("nobrand")}) == []


def test_storefront_brand_paging_fields(anonymous):
    body = anonymous.ok("/product/storefront/brands/paging", params={"pageNo": 0, "pageSize": 1})
    assert len(body["brandContent"]) == 1
    assert body["pageNo"] == 0
    assert body["pageSize"] == 1
    assert body["totalElements"] >= 4
    assert body["totalPages"] == body["totalElements"]
    assert body["isLast"] is False


def test_storefront_brand_paging_defaults(anonymous):
    body = anonymous.ok("/product/storefront/brands/paging")
    assert body["pageNo"] == 0
    assert body["pageSize"] == 10
    assert len(body["brandContent"]) == min(10, body["totalElements"])


def test_storefront_brand_paging_beyond_last_page_is_empty(anonymous):
    body = anonymous.ok("/product/storefront/brands/paging", params={"pageNo": 100000, "pageSize": 10})
    assert body["brandContent"] == []
    assert body["pageNo"] == 100000
    assert body["isLast"] is True


@pytest.mark.quirk
def test_storefront_brand_paging_with_zero_page_size_is_server_error(anonymous):
    assert anonymous.get("/product/storefront/brands/paging", params={"pageSize": 0}).status_code == 500


def test_products_of_sample_brand(anonymous):
    products = anonymous.ok("/product/storefront/brand/apple/products")
    slugs = {p["slug"] for p in products}
    assert {"iphone-15", "iphone-15-pro", "iphone-15-plus", "iphone-15-pro-max", "ipad-pro-11-m4",
            "macbook-pro-14-m3-pro", "macbook-air-m2", "macbook-air-m3", "ipad-109-inch-10th-generation"} <= slugs
    assert "samsung-galaxy-z-fold6" not in slugs
    iphone = next(p for p in products if p["slug"] == "iphone-15")
    assert iphone["name"] == "iPhone 15"
    assert iphone["thumbnailUrl"].endswith("iphone15_thumbnail.jpg")


def test_products_of_unknown_brand_is_not_found(anonymous):
    assert anonymous.get(f"/product/storefront/brand/{unique('nobrand')}/products").status_code == 404


# ---------------------------------------------------------------- create / read

def test_create_brand_echoes_fields(admin):
    name, slug = unique("Brand"), unique("brand")
    r = admin.post("/product/backoffice/brands", json={"name": name, "slug": slug, "isPublish": True})
    assert r.status_code == 201
    body = r.json()
    assert body["name"] == name and body["slug"] == slug and body["isPublish"] is True
    assert isinstance(body["id"], int)
    assert r.headers.get("location", "").endswith(f"/brands/{body['id']}")


def test_created_brand_is_readable_by_id(admin):
    brand = new_brand(admin, publish=False)
    assert admin.ok(f"/product/backoffice/brands/{brand['id']}") == brand
    assert brand["isPublish"] is False


def test_created_brand_appears_in_backoffice_and_storefront_lists(admin, anonymous):
    brand = new_brand(admin)
    assert brand in admin.ok("/product/backoffice/brands", params={"brandName": brand["name"]})
    assert anonymous.ok("/product/storefront/brands", params={"brandName": brand["name"]}) == [brand]


def test_created_brand_appears_exactly_once_across_pages(admin, anonymous):
    brand = new_brand(admin)
    matches = [b for b in all_brand_pages(anonymous) if b["id"] == brand["id"]]
    assert matches == [brand]


@pytest.mark.quirk
def test_storefront_lists_unpublished_brands(admin, anonymous):
    brand = new_brand(admin, publish=False)
    assert anonymous.ok("/product/storefront/brands", params={"brandName": brand["name"]}) == [brand]


def test_new_brand_has_no_storefront_products(admin, anonymous):
    brand = new_brand(admin)
    assert anonymous.ok(f"/product/storefront/brand/{brand['slug']}/products") == []


def test_brands_by_ids_skips_unknown_ids(admin):
    a, b = new_brand(admin), new_brand(admin)
    got = admin.ok("/product/backoffice/brands/by-ids", params={"ids": [a["id"], b["id"], MISSING_ID]})
    assert sorted(got, key=lambda x: x["id"]) == sorted([a, b], key=lambda x: x["id"])


def test_brands_by_ids_requires_ids(admin):
    assert admin.get("/product/backoffice/brands/by-ids").status_code == 400


def test_get_unknown_brand_is_not_found(admin):
    assert admin.get(f"/product/backoffice/brands/{MISSING_ID}").status_code == 404


# ---------------------------------------------------------------- validation

@pytest.mark.parametrize("override", [
    {"name": ""}, {"name": "   "}, {"name": None}, {"slug": ""}, {"slug": None},
], ids=["empty-name", "blank-name", "null-name", "empty-slug", "null-slug"])
def test_create_brand_rejects_blank_name_or_slug(admin, override):
    body = {"name": unique("Brand"), "slug": unique("brand"), "isPublish": True}
    body.update(override)
    assert admin.post("/product/backoffice/brands", json=body).status_code == 400


def test_create_brand_with_duplicate_name_is_rejected(admin):
    brand = new_brand(admin)
    r = admin.post("/product/backoffice/brands", json={"name": brand["name"], "slug": unique("b"), "isPublish": True})
    assert r.status_code == 400
    assert admin.ok("/product/backoffice/brands", params={"brandName": brand["name"]}) == [brand]


def test_duplicate_name_check_is_case_sensitive(admin):
    brand = new_brand(admin, name=unique("brand"))
    r = admin.post("/product/backoffice/brands",
                   json={"name": brand["name"].upper(), "slug": unique("b"), "isPublish": True})
    assert r.status_code == 201


@pytest.mark.quirk
def test_duplicate_brand_slug_is_accepted(admin):
    brand = new_brand(admin)
    r = admin.post("/product/backoffice/brands", json={"name": unique("Brand"), "slug": brand["slug"], "isPublish": True})
    assert r.status_code == 201


def test_brand_name_length_boundary(admin):
    ok_name = unique("b") + "x" * (255 - len(unique("b")))
    assert len(ok_name) == 255
    r = admin.post("/product/backoffice/brands", json={"name": ok_name, "slug": unique("b"), "isPublish": True})
    assert r.status_code == 201
    assert r.json()["name"] == ok_name
    too_long = ok_name[:-1] + "yz"
    r = admin.post("/product/backoffice/brands", json={"name": too_long, "slug": unique("b"), "isPublish": True})
    assert r.status_code == 400


@pytest.mark.quirk
def test_create_brand_without_publish_flag_is_server_error(admin):
    r = admin.post("/product/backoffice/brands", json={"name": unique("Brand"), "slug": unique("brand")})
    assert r.status_code == 500


# ---------------------------------------------------------------- update

def test_update_brand_changes_all_fields(admin, anonymous):
    brand = new_brand(admin)
    name, slug = unique("Renamed"), unique("renamed")
    r = admin.put(f"/product/backoffice/brands/{brand['id']}", json={"name": name, "slug": slug, "isPublish": False})
    assert r.status_code == 204
    assert admin.ok(f"/product/backoffice/brands/{brand['id']}") == {
        "id": brand["id"], "name": name, "slug": slug, "isPublish": False}
    assert anonymous.ok("/product/storefront/brands", params={"brandName": brand["name"]}) == []


def test_update_brand_keeping_its_own_name_is_allowed(admin):
    brand = new_brand(admin)
    r = admin.put(f"/product/backoffice/brands/{brand['id']}",
                  json={"name": brand["name"], "slug": unique("brand"), "isPublish": True})
    assert r.status_code == 204


def test_update_brand_to_another_brands_name_is_rejected(admin):
    a, b = new_brand(admin), new_brand(admin)
    r = admin.put(f"/product/backoffice/brands/{b['id']}", json={"name": a["name"], "slug": b["slug"], "isPublish": True})
    assert r.status_code == 400
    assert admin.ok(f"/product/backoffice/brands/{b['id']}") == b


def test_update_brand_with_blank_name_is_rejected(admin):
    brand = new_brand(admin)
    r = admin.put(f"/product/backoffice/brands/{brand['id']}", json={"name": "", "slug": "x", "isPublish": True})
    assert r.status_code == 400
    assert admin.ok(f"/product/backoffice/brands/{brand['id']}") == brand


def test_update_unknown_brand_is_not_found(admin):
    r = admin.put(f"/product/backoffice/brands/{MISSING_ID}",
                  json={"name": unique("Brand"), "slug": unique("brand"), "isPublish": True})
    assert r.status_code == 404


def test_renamed_brand_is_shown_on_its_products(admin, anonymous):
    brand = new_brand(admin)
    product = new_product(admin, brand_id=brand["id"])
    new_name, new_slug = unique("Renamed"), unique("renamed")
    assert admin.put(f"/product/backoffice/brands/{brand['id']}",
                     json={"name": new_name, "slug": new_slug, "isPublish": True}).status_code == 204
    assert anonymous.ok(f"/product/storefront/product/{product['slug']}")["brandName"] == new_name
    assert [p["slug"] for p in anonymous.ok(f"/product/storefront/brand/{new_slug}/products")] == [product["slug"]]
    assert anonymous.get(f"/product/storefront/brand/{brand['slug']}/products").status_code == 404


# ---------------------------------------------------------------- brand products on the storefront

def test_brand_products_list_published_products_in_creation_order(admin, anonymous):
    brand = new_brand(admin)
    first = new_product(admin, brand_id=brand["id"])
    hidden = new_product(admin, brand_id=brand["id"], isPublished=False)
    second = new_product(admin, brand_id=brand["id"], isVisibleIndividually=False)
    products = anonymous.ok(f"/product/storefront/brand/{brand['slug']}/products")
    assert [p["slug"] for p in products] == [first["slug"], second["slug"]]
    assert hidden["slug"] not in {p["slug"] for p in products}
    assert products[0] == {"id": first["id"], "name": first["name"], "slug": first["slug"], "thumbnailUrl": ""}


def test_unpublishing_a_brand_does_not_hide_its_products(admin, anonymous):
    brand = new_brand(admin)
    product = new_product(admin, brand_id=brand["id"])
    assert admin.put(f"/product/backoffice/brands/{brand['id']}",
                     json={"name": brand["name"], "slug": brand["slug"], "isPublish": False}).status_code == 204
    assert [p["slug"] for p in anonymous.ok(f"/product/storefront/brand/{brand['slug']}/products")] == [product["slug"]]
    assert anonymous.ok(f"/product/storefront/product/{product['slug']}")["brandName"] == brand["name"]


# ---------------------------------------------------------------- delete

def test_delete_brand_without_products(admin, anonymous):
    brand = new_brand(admin)
    assert admin.delete(f"/product/backoffice/brands/{brand['id']}").status_code == 204
    assert admin.get(f"/product/backoffice/brands/{brand['id']}").status_code == 404
    assert anonymous.ok("/product/storefront/brands", params={"brandName": brand["name"]}) == []
    assert anonymous.get(f"/product/storefront/brand/{brand['slug']}/products").status_code == 404
    assert admin.delete(f"/product/backoffice/brands/{brand['id']}").status_code == 404


def test_delete_unknown_brand_is_not_found(admin):
    assert admin.delete(f"/product/backoffice/brands/{MISSING_ID}").status_code == 404


def test_brand_with_products_cannot_be_deleted(admin):
    brand = new_brand(admin)
    new_product(admin, brand_id=brand["id"])
    assert admin.delete(f"/product/backoffice/brands/{brand['id']}").status_code == 400
    assert admin.ok(f"/product/backoffice/brands/{brand['id']}") == brand


def test_brand_with_only_deleted_products_still_cannot_be_deleted(admin):
    brand = new_brand(admin)
    product = new_product(admin, brand_id=brand["id"])
    assert admin.delete(f"/product/backoffice/products/{product['id']}").status_code == 204
    assert admin.delete(f"/product/backoffice/brands/{brand['id']}").status_code == 400


def test_brand_name_can_be_reused_after_delete(admin):
    brand = new_brand(admin)
    assert admin.delete(f"/product/backoffice/brands/{brand['id']}").status_code == 204
    r = admin.post("/product/backoffice/brands", json={"name": brand["name"], "slug": brand["slug"], "isPublish": True})
    assert r.status_code == 201
    assert r.json()["id"] != brand["id"]


# ---------------------------------------------------------------- authorization

READS = ["/product/backoffice/brands", "/product/backoffice/brands/paging", "/product/backoffice/brands/1",
         "/product/backoffice/brands/by-ids?ids=1"]


@pytest.mark.parametrize("path", READS)
def test_backoffice_brand_reads_require_login(anonymous, path):
    assert anonymous.get(path).status_code == 401


@pytest.mark.parametrize("path", READS)
def test_backoffice_brand_reads_forbidden_for_customer(customer, path):
    assert customer.get(path).status_code == 403


def test_backoffice_brand_writes_rejected_for_anonymous(admin, anonymous):
    brand = new_brand(admin)
    body = {"name": unique("Brand"), "slug": unique("brand"), "isPublish": True}
    assert anonymous.post("/product/backoffice/brands", json=body).status_code in (401, 403)
    assert anonymous.put(f"/product/backoffice/brands/{brand['id']}", json=body).status_code in (401, 403)
    assert anonymous.delete(f"/product/backoffice/brands/{brand['id']}").status_code in (401, 403)
    assert admin.ok(f"/product/backoffice/brands/{brand['id']}") == brand
    assert admin.ok("/product/backoffice/brands", params={"brandName": body["name"]}) == []


def test_backoffice_brand_writes_forbidden_for_customer(admin, customer):
    brand = new_brand(admin)
    body = {"name": unique("Brand"), "slug": unique("brand"), "isPublish": True}
    assert customer.post("/product/backoffice/brands", json=body).status_code == 403
    assert customer.put(f"/product/backoffice/brands/{brand['id']}", json=body).status_code == 403
    assert customer.delete(f"/product/backoffice/brands/{brand['id']}").status_code == 403
    assert admin.ok(f"/product/backoffice/brands/{brand['id']}") == brand
    assert admin.ok("/product/backoffice/brands", params={"brandName": body["name"]}) == []


def test_storefront_brand_endpoints_are_public_for_customers(customer):
    assert customer.get("/product/storefront/brands").status_code == 200
    assert customer.get("/product/storefront/brands/paging").status_code == 200
    assert customer.get("/product/storefront/brand/apple/products").status_code == 200
