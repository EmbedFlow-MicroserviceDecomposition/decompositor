"""Product backoffice: create, read, update, delete, listing, export and lookups of products."""
import math

import pytest

from conftest import unique

P = "/product/backoffice/products"
SF = "/product/storefront"


# ---------------------------------------------------------------- helpers

def product_body(**overrides):
    """A valid product body. Every product gets a unique slug, SKU and GTIN (never a null SKU)."""
    key = unique("pa")
    body = {
        "name": f"PA {key}",
        "slug": key,
        "sku": f"sku-{key}",
        "gtin": f"gtin-{key}",
        "price": 10.5,
        "isAllowedToOrder": True,
        "isPublished": True,
        "isFeatured": False,
        "isVisibleIndividually": True,
        "stockTrackingEnabled": True,
        "weight": 1.5,
        "dimensionUnit": "CM",
        "length": 20.0,
        "width": 10.0,
        "height": 5.0,
        "metaTitle": "meta title",
        "metaKeyword": "meta keyword",
        "taxClassId": 1,
        "categoryIds": [],
        "productImageIds": [],
        "relatedProductIds": [],
        "variations": [],
        "productOptionValues": [],
        "productOptionValueDisplays": [],
    }
    body.update(overrides)
    return body


def create_product(admin, **overrides):
    body = product_body(**overrides)
    r = admin.post(P, json=body)
    assert r.status_code == 201, f"create product: {r.status_code}"
    return r.json()["id"], body


def create_option(admin):
    r = admin.post("/product/backoffice/product-options", json={"name": f"PA option {unique()}"})
    assert r.status_code == 201
    return r.json()["id"]


def update_body(body, option_id, **overrides):
    """PUT body for a product. The update endpoint needs at least one known product option."""
    b = dict(body)
    b["productOptionValues"] = [{"productOptionId": option_id, "displayType": "text", "displayOrder": 1,
                                 "value": ["x"]}]
    b["productOptionValueDisplays"] = []
    b["variations"] = []
    b.update(overrides)
    return b


def create_brand(admin):
    key = unique("pab")
    r = admin.post("/product/backoffice/brands", json={"name": f"PA Brand {key}", "slug": key, "isPublish": True})
    assert r.status_code == 201
    return r.json()


def create_category(admin):
    key = unique("pac")
    r = admin.post("/product/backoffice/categories",
                   json={"name": f"PA Cat {key}", "slug": key, "isPublish": True, "displayOrder": 1})
    assert r.status_code == 201
    return r.json()


def storefront_status(anonymous, slug):
    return anonymous.get(f"{SF}/product/{slug}").status_code


# ---------------------------------------------------------------- create

def test_create_returns_id_name_and_slug(admin):
    body = product_body()
    r = admin.post(P, json=body)
    assert r.status_code == 201
    data = r.json()
    assert isinstance(data["id"], int)
    assert data["name"] == body["name"]
    assert data["slug"] == body["slug"]


def test_created_product_is_readable_in_backoffice(admin):
    pid, body = create_product(admin)
    d = admin.ok(f"{P}/{pid}")
    assert d["id"] == pid
    expected = {
        "name": body["name"], "slug": body["slug"], "sku": body["sku"], "gtin": body["gtin"], "price": 10.5,
        "isAllowedToOrder": True, "isPublished": True, "isFeatured": False, "isVisible": True,
        "stockTrackingEnabled": True, "weight": 1.5, "dimensionUnit": "CM", "length": 20.0, "width": 10.0,
        "height": 5.0, "metaTitle": "meta title", "metaKeyword": "meta keyword", "taxClassId": 1,
        "brandId": None, "categories": [], "thumbnailMedia": None, "productImageMedias": [], "parentId": None,
    }
    for k, v in expected.items():
        assert d[k] == v, k


def test_created_product_is_on_storefront(admin, anonymous):
    pid, body = create_product(admin, specification="spec text")
    d = anonymous.ok(f"{SF}/product/{body['slug']}")
    assert d["id"] == pid
    assert d["name"] == body["name"]
    assert d["price"] == 10.5
    assert d["isPublished"] is True
    assert d["isAllowedToOrder"] is True
    assert d["isFeatured"] is False
    assert d["hasOptions"] is False
    assert d["specification"] == "spec text"
    assert d["brandName"] is None
    assert d["productCategories"] == []
    assert d["productAttributeGroups"] == []


@pytest.mark.quirk
def test_create_swaps_short_and_long_description(admin, anonymous):
    # On create, description and shortDescription are stored swapped and metaDescription takes the description.
    pid, body = create_product(admin, shortDescription="the short one", description="the long one",
                               metaDescription="the meta one")
    d = admin.ok(f"{P}/{pid}")
    assert d["shortDescription"] == "the long one"
    assert d["description"] == "the short one"
    assert d["metaDescription"] == "the long one"
    s = anonymous.ok(f"{SF}/product/{body['slug']}")
    assert s["shortDescription"] == "the long one"
    assert s["description"] == "the short one"


def test_slug_is_stored_in_lower_case(admin, anonymous):
    key = unique("pa")
    r = admin.post(P, json=product_body(slug=f"MiXeD-{key}"))
    assert r.status_code == 201
    assert r.json()["slug"] == f"mixed-{key}"
    assert storefront_status(anonymous, f"mixed-{key}") == 200


def test_zero_price_is_accepted(admin):
    pid, _ = create_product(admin, price=0)
    assert admin.ok(f"{P}/{pid}")["price"] == 0


def test_length_equal_to_width_is_accepted(admin):
    pid, _ = create_product(admin, length=10.0, width=10.0)
    d = admin.ok(f"{P}/{pid}")
    assert (d["length"], d["width"]) == (10.0, 10.0)


def test_name_of_255_characters_is_accepted(admin):
    name = "N" * 255
    pid, _ = create_product(admin, name=name)
    assert admin.ok(f"{P}/{pid}")["name"] == name


@pytest.mark.parametrize("overrides", [
    {"name": ""},
    {"name": "   "},
    {"slug": ""},
    {"price": -0.01},
    {"length": 5.0, "width": 10.0},
    {"name": "N" * 256},
], ids=["empty-name", "blank-name", "empty-slug", "negative-price", "length-below-width", "name-too-long"])
def test_create_rejects_invalid_body(admin, anonymous, overrides):
    body = product_body(**overrides)
    r = admin.post(P, json=body)
    assert r.status_code == 400
    if body["slug"]:
        assert storefront_status(anonymous, body["slug"]) == 404


@pytest.mark.parametrize("missing", ["price", "length", "variations"])
def test_create_without_required_field_is_rejected(admin, anonymous, missing):
    body = product_body()
    del body[missing]
    r = admin.post(P, json=body)
    assert r.status_code >= 400
    assert storefront_status(anonymous, body["slug"]) == 404


@pytest.mark.parametrize("field", ["slug", "sku", "gtin"])
def test_create_rejects_duplicate_unique_field(admin, anonymous, field):
    _, first = create_product(admin)
    body = product_body(**{field: first[field]})
    r = admin.post(P, json=body)
    assert r.status_code == 400
    if field != "slug":
        assert storefront_status(anonymous, body["slug"]) == 404


def test_duplicate_slug_check_ignores_case(admin):
    _, first = create_product(admin)
    r = admin.post(P, json=product_body(slug=first["slug"].upper()))
    assert r.status_code == 400


def test_empty_gtin_may_be_shared(admin):
    create_product(admin, gtin="")
    create_product(admin, gtin="")


def test_slug_sku_and_gtin_are_reusable_after_delete(admin, anonymous):
    pid, first = create_product(admin)
    assert admin.delete(f"{P}/{pid}").status_code == 204
    pid2, _ = create_product(admin, slug=first["slug"], sku=first["sku"], gtin=first["gtin"])
    assert pid2 != pid
    assert anonymous.ok(f"{SF}/product/{first['slug']}")["id"] == pid2


def test_create_with_unknown_brand_is_404(admin, anonymous):
    body = product_body(brandId=987654321)
    assert admin.post(P, json=body).status_code == 404
    assert storefront_status(anonymous, body["slug"]) == 404


def test_create_with_unknown_category_is_400(admin, anonymous):
    body = product_body(categoryIds=[987654321])
    assert admin.post(P, json=body).status_code == 400
    assert storefront_status(anonymous, body["slug"]) == 404


def test_brand_and_categories_are_linked(admin, anonymous):
    brand = create_brand(admin)
    c1, c2 = create_category(admin), create_category(admin)
    pid, body = create_product(admin, brandId=brand["id"], categoryIds=[c1["id"], c2["id"]])
    d = admin.ok(f"{P}/{pid}")
    assert d["brandId"] == brand["id"]
    assert sorted(c["id"] for c in d["categories"]) == sorted([c1["id"], c2["id"]])
    assert sorted(c["slug"] for c in d["categories"]) == sorted([c1["slug"], c2["slug"]])
    s = anonymous.ok(f"{SF}/product/{body['slug']}")
    assert s["brandName"] == brand["name"]
    assert sorted(s["productCategories"]) == sorted([c1["name"], c2["name"]])


def test_backoffice_category_product_listing(admin):
    cat = create_category(admin)
    ids = [create_product(admin, categoryIds=[cat["id"]])[0] for _ in range(3)]
    page = admin.ok(f"/product/backoffice/category/{cat['slug']}/products", params={"pageSize": 10})
    assert sorted(p["id"] for p in page["productContent"]) == sorted(ids)
    assert page["totalElements"] == 3
    first = admin.ok(f"/product/backoffice/category/{cat['slug']}/products")
    assert first["pageSize"] == 2
    assert len(first["productContent"]) == 2
    assert first["totalPages"] == 2
    assert first["isLast"] is False


def test_get_unknown_product_is_404(admin):
    assert admin.get(f"{P}/987654321").status_code == 404


# ---------------------------------------------------------------- update

def test_update_changes_fields(admin, anonymous):
    pid, body = create_product(admin)
    opt = create_option(admin)
    new = update_body(body, opt, name=body["name"] + " v2", price=99.99, shortDescription="short v2",
                      description="long v2", specification="spec v2", metaTitle="mt2", metaKeyword="mk2",
                      metaDescription="md2", isFeatured=True, isAllowedToOrder=False, stockTrackingEnabled=False,
                      weight=3.0, dimensionUnit="INCH", length=30.0, width=30.0, height=9.0, taxClassId=2)
    assert admin.put(f"{P}/{pid}", json=new).status_code == 204
    d = admin.ok(f"{P}/{pid}")
    expected = {"name": body["name"] + " v2", "price": 99.99, "shortDescription": "short v2",
                "description": "long v2", "specification": "spec v2", "metaTitle": "mt2", "metaKeyword": "mk2",
                "metaDescription": "md2", "isFeatured": True, "isAllowedToOrder": False,
                "stockTrackingEnabled": False, "weight": 3.0, "dimensionUnit": "INCH", "length": 30.0,
                "width": 30.0, "height": 9.0, "taxClassId": 2, "slug": body["slug"], "sku": body["sku"],
                "gtin": body["gtin"]}
    for k, v in expected.items():
        assert d[k] == v, k
    s = anonymous.ok(f"{SF}/product/{body['slug']}")
    assert s["name"] == body["name"] + " v2"
    assert s["price"] == 99.99
    assert s["isAllowedToOrder"] is False
    assert s["isFeatured"] is True


def test_update_keeps_own_slug_sku_and_gtin(admin):
    pid, body = create_product(admin)
    opt = create_option(admin)
    assert admin.put(f"{P}/{pid}", json=update_body(body, opt, price=1.0)).status_code == 204
    assert admin.ok(f"{P}/{pid}")["price"] == 1.0


@pytest.mark.quirk
def test_update_without_product_options_is_rejected(admin):
    # A plain product cannot be updated unless the body names an existing product option.
    pid, body = create_product(admin)
    r = admin.put(f"{P}/{pid}", json=dict(body, name="changed"))
    assert r.status_code == 400
    assert admin.ok(f"{P}/{pid}")["name"] == body["name"]


def test_update_changes_slug(admin, anonymous):
    pid, body = create_product(admin)
    opt = create_option(admin)
    new_slug = unique("PA-NEW")
    assert admin.put(f"{P}/{pid}", json=update_body(body, opt, slug=new_slug)).status_code == 204
    assert admin.ok(f"{P}/{pid}")["slug"] == new_slug.lower()
    assert storefront_status(anonymous, body["slug"]) == 404
    assert anonymous.ok(f"{SF}/product/{new_slug.lower()}")["id"] == pid


def test_update_brand_and_category(admin, anonymous):
    b1, b2 = create_brand(admin), create_brand(admin)
    c1, c2 = create_category(admin), create_category(admin)
    pid, body = create_product(admin, brandId=b1["id"], categoryIds=[c1["id"]])
    opt = create_option(admin)
    assert admin.put(f"{P}/{pid}", json=update_body(body, opt, brandId=b2["id"],
                                                    categoryIds=[c2["id"]])).status_code == 204
    d = admin.ok(f"{P}/{pid}")
    assert d["brandId"] == b2["id"]
    assert [c["id"] for c in d["categories"]] == [c2["id"]]
    s = anonymous.ok(f"{SF}/product/{body['slug']}")
    assert s["brandName"] == b2["name"]
    assert s["productCategories"] == [c2["name"]]


@pytest.mark.quirk
def test_update_with_unchanged_categories_removes_them(admin):
    cat = create_category(admin)
    pid, body = create_product(admin, categoryIds=[cat["id"]])
    opt = create_option(admin)
    assert admin.put(f"{P}/{pid}", json=update_body(body, opt, categoryIds=[cat["id"]])).status_code == 204
    assert admin.ok(f"{P}/{pid}")["categories"] == []


def test_update_unknown_product_is_404(admin):
    opt = create_option(admin)
    assert admin.put(f"{P}/987654321", json=update_body(product_body(), opt)).status_code == 404


@pytest.mark.parametrize("overrides", [
    {"name": ""}, {"price": -1.0}, {"length": 1.0, "width": 2.0},
], ids=["empty-name", "negative-price", "length-below-width"])
def test_update_rejects_invalid_body(admin, overrides):
    pid, body = create_product(admin)
    opt = create_option(admin)
    assert admin.put(f"{P}/{pid}", json=update_body(body, opt, **overrides)).status_code == 400
    d = admin.ok(f"{P}/{pid}")
    assert (d["name"], d["price"], d["length"], d["width"]) == (body["name"], 10.5, 20.0, 10.0)


@pytest.mark.parametrize("field", ["slug", "sku", "gtin"])
def test_update_rejects_unique_field_of_other_product(admin, field):
    _, other = create_product(admin)
    pid, body = create_product(admin)
    opt = create_option(admin)
    assert admin.put(f"{P}/{pid}", json=update_body(body, opt, **{field: other[field]})).status_code == 400
    assert admin.ok(f"{P}/{pid}")[field] == body[field]


def test_unpublish_and_republish_via_update(admin, anonymous):
    pid, body = create_product(admin)
    opt = create_option(admin)
    assert admin.put(f"{P}/{pid}", json=update_body(body, opt, isPublished=False)).status_code == 204
    assert storefront_status(anonymous, body["slug"]) == 404
    assert admin.ok(f"{P}/{pid}")["isPublished"] is False
    assert admin.put(f"{P}/{pid}", json=update_body(body, opt, isPublished=True)).status_code == 204
    assert storefront_status(anonymous, body["slug"]) == 200


# ---------------------------------------------------------------- delete

def test_delete_unpublishes_product(admin, anonymous):
    pid, body = create_product(admin)
    assert admin.delete(f"{P}/{pid}").status_code == 204
    d = admin.ok(f"{P}/{pid}")
    assert d["isPublished"] is False
    assert d["name"] == body["name"]
    assert storefront_status(anonymous, body["slug"]) == 404


def test_delete_twice_is_204(admin):
    pid, _ = create_product(admin)
    assert admin.delete(f"{P}/{pid}").status_code == 204
    assert admin.delete(f"{P}/{pid}").status_code == 204


def test_delete_unknown_product_is_404(admin):
    assert admin.delete(f"{P}/987654321").status_code == 404


# ---------------------------------------------------------------- listing and export

def test_list_filters_by_name_case_insensitively(admin):
    brand = create_brand(admin)
    key = unique("PAName")
    pid, _ = create_product(admin, name=f"Widget {key}", brandId=brand["id"])
    page = admin.ok(P, params={"product-name": key.lower()})
    assert [p["id"] for p in page["productContent"]] == [pid]
    page = admin.ok(P, params={"product-name": f"  WIDGET {key.upper()}  "})
    assert [p["id"] for p in page["productContent"]] == [pid]
    row = page["productContent"][0]
    assert row["name"] == f"Widget {key}"
    assert row["isPublished"] is True and row["isVisibleIndividually"] is True
    assert row["price"] == 10.5 and row["taxClassId"] == 1 and row["parentId"] is None


def test_list_filters_by_exact_brand_name(admin):
    brand = create_brand(admin)
    ids = [create_product(admin, brandId=brand["id"])[0] for _ in range(2)]
    page = admin.ok(P, params={"brand-name": brand["name"], "pageSize": 10})
    assert [p["id"] for p in page["productContent"]] == sorted(ids)
    assert page["totalElements"] == 2
    assert admin.ok(P, params={"brand-name": brand["name"].lower()})["totalElements"] == 0
    assert admin.ok(P, params={"brand-name": brand["name"][:-1]})["totalElements"] == 0


def test_list_pagination(admin):
    brand = create_brand(admin)
    ids = [create_product(admin, brandId=brand["id"])[0] for _ in range(3)]
    p0 = admin.ok(P, params={"brand-name": brand["name"], "pageSize": 2, "pageNo": 0})
    assert [p["id"] for p in p0["productContent"]] == ids[:2]
    assert (p0["pageNo"], p0["pageSize"], p0["totalElements"], p0["totalPages"], p0["isLast"]) == (0, 2, 3, 2, False)
    p1 = admin.ok(P, params={"brand-name": brand["name"], "pageSize": 2, "pageNo": 1})
    assert [p["id"] for p in p1["productContent"]] == ids[2:]
    assert (p1["pageNo"], p1["isLast"]) == (1, True)
    p9 = admin.ok(P, params={"brand-name": brand["name"], "pageSize": 2, "pageNo": 9})
    assert p9["productContent"] == []
    assert p9["totalElements"] == 3


def test_list_default_page_size_is_five(admin):
    page = admin.ok(P)
    assert page["pageNo"] == 0
    assert page["pageSize"] == 5
    assert len(page["productContent"]) <= 5
    assert page["totalPages"] == math.ceil(page["totalElements"] / 5)


@pytest.mark.parametrize("params", [{"pageNo": -1}, {"pageSize": 0}, {"pageNo": "abc"}],
                         ids=["negative-page", "zero-size", "non-numeric"])
def test_list_rejects_bad_paging(admin, params):
    assert admin.get(P, params=params).status_code >= 400


def test_list_hides_unpublished_and_not_individually_visible(admin):
    brand = create_brand(admin)
    shown, _ = create_product(admin, brandId=brand["id"])
    create_product(admin, brandId=brand["id"], isPublished=False)
    create_product(admin, brandId=brand["id"], isVisibleIndividually=False)
    deleted, _ = create_product(admin, brandId=brand["id"])
    admin.delete(f"{P}/{deleted}")
    page = admin.ok(P, params={"brand-name": brand["name"], "pageSize": 10})
    assert [p["id"] for p in page["productContent"]] == [shown]


@pytest.mark.quirk
def test_list_hides_products_without_brand(admin):
    key = unique("PANoBrand")
    create_product(admin, name=f"Gadget {key}")
    assert admin.ok(P, params={"product-name": key})["totalElements"] == 0
    assert admin.ok("/product/backoffice/export/products", params={"product-name": key}) == []


def test_export_returns_full_rows(admin):
    brand = create_brand(admin)
    pid, body = create_product(admin, brandId=brand["id"], specification="spec")
    hidden, _ = create_product(admin, brandId=brand["id"], isPublished=False)
    rows = admin.ok("/product/backoffice/export/products", params={"brand-name": brand["name"]})
    assert [r["id"] for r in rows] == [pid]
    row = rows[0]
    expected = {"name": body["name"], "sku": body["sku"], "gtin": body["gtin"], "slug": body["slug"],
                "specification": "spec", "isAllowedToOrder": True, "isPublished": True, "isFeatured": False,
                "isVisible": True, "stockTrackingEnabled": True, "price": 10.5, "brandId": brand["id"],
                "brandName": brand["name"], "metaTitle": "meta title", "metaKeyword": "meta keyword"}
    for k, v in expected.items():
        assert row[k] == v, k


def test_export_filters_by_name(admin):
    brand = create_brand(admin)
    key = unique("PAExp")
    pid, _ = create_product(admin, name=f"Thing {key}", brandId=brand["id"])
    create_product(admin, brandId=brand["id"])
    rows = admin.ok("/product/backoffice/export/products",
                    params={"product-name": key.upper(), "brand-name": brand["name"]})
    assert [r["id"] for r in rows] == [pid]


# ---------------------------------------------------------------- lookups

def test_products_by_ids(admin):
    a, body_a = create_product(admin)
    b, _ = create_product(admin, isPublished=False)
    rows = admin.ok(f"{P}/by-ids", params={"ids": [a, b, 987654321]})
    assert sorted(r["id"] for r in rows) == sorted([a, b])
    row = next(r for r in rows if r["id"] == a)
    assert (row["name"], row["slug"], row["price"], row["isPublished"]) == (body_a["name"], body_a["slug"], 10.5, True)
    assert next(r for r in rows if r["id"] == b)["isPublished"] is False


def test_products_by_ids_requires_ids(admin):
    assert admin.get(f"{P}/by-ids").status_code == 400


def test_products_by_brands(admin):
    brand = create_brand(admin)
    ids = [create_product(admin, brandId=brand["id"])[0] for _ in range(2)]
    hidden, _ = create_product(admin, brandId=brand["id"], isPublished=False)
    rows = admin.ok(f"{P}/by-brands", params={"ids": [brand["id"]]})
    assert [r["id"] for r in rows] == sorted(ids + [hidden])


def test_latest_products(admin):
    assert admin.ok(f"{P}/latest/0") == []
    assert admin.ok(f"{P}/latest/-3") == []
    assert len(admin.ok(f"{P}/latest/3")) == 3
    older, _ = create_product(admin)
    newer, _ = create_product(admin)
    rows = admin.ok(f"{P}/latest/100000")
    ids = [r["id"] for r in rows]
    assert ids.index(newer) < ids.index(older)


def test_related_products(admin, anonymous):
    r1, b1 = create_product(admin)
    r2, _ = create_product(admin, isPublished=False)
    pid, _ = create_product(admin, relatedProductIds=[r1, r2])
    rows = admin.ok(f"{P}/related-products/{pid}")
    assert sorted(r["id"] for r in rows) == sorted([r1, r2])
    assert next(r for r in rows if r["id"] == r1)["name"] == b1["name"]
    page = anonymous.ok(f"{SF}/products/related-products/{pid}")
    assert [p["id"] for p in page["productContent"]] == [r1]
    assert admin.ok(f"{P}/related-products/{r1}") == []


def test_update_replaces_related_products(admin):
    r1, _ = create_product(admin)
    r2, _ = create_product(admin)
    pid, body = create_product(admin, relatedProductIds=[r1])
    opt = create_option(admin)
    assert admin.put(f"{P}/{pid}", json=update_body(body, opt, relatedProductIds=[r2])).status_code == 204
    assert [r["id"] for r in admin.ok(f"{P}/related-products/{pid}")] == [r2]


def test_related_products_of_unknown_product_is_404(admin):
    assert admin.get(f"{P}/related-products/987654321").status_code == 404


def test_products_for_warehouse(admin):
    pid, body = create_product(admin)
    url = f"{P}/for-warehouse"
    rows = admin.ok(url, params={"name": body["name"].upper(), "sku": unique("nomatch"), "selection": "ALL"})
    assert rows == [{"id": pid, "name": body["name"], "sku": body["sku"]}]
    rows = admin.ok(url, params={"name": unique("nomatch"), "sku": body["sku"].upper(), "selection": "ALL"})
    assert [r["id"] for r in rows] == [pid]
    rows = admin.ok(url, params={"name": unique("nomatch"), "sku": body["sku"], "selection": "YES",
                                 "productIds": [pid]})
    assert [r["id"] for r in rows] == [pid]
    rows = admin.ok(url, params={"name": unique("nomatch"), "sku": body["sku"], "selection": "NO",
                                 "productIds": [pid]})
    assert rows == []
    rows = admin.ok(url, params={"name": unique("nomatch"), "sku": body["sku"], "selection": "NO"})
    assert [r["id"] for r in rows] == [pid]


def test_products_for_warehouse_requires_name_and_sku(admin):
    assert admin.get(f"{P}/for-warehouse", params={"sku": "x", "selection": "ALL"}).status_code == 400
    assert admin.get(f"{P}/for-warehouse", params={"name": "x", "selection": "ALL"}).status_code == 400


def test_update_quantity_accepts_known_and_unknown_products(admin):
    pid, _ = create_product(admin)
    r = admin.put(f"{P}/update-quantity", json=[{"productId": pid, "stockQuantity": 42},
                                               {"productId": 987654321, "stockQuantity": 1}])
    assert r.status_code == 204


# ---------------------------------------------------------------- storefront visibility

def test_storefront_visibility_flags(admin, anonymous):
    key = unique("PAVis")
    visible, _ = create_product(admin, name=f"{key} visible")
    hidden_listing, hb = create_product(admin, name=f"{key} hidden", isVisibleIndividually=False)
    unpublished, ub = create_product(admin, name=f"{key} unpublished", isPublished=False)
    featured, _ = create_product(admin, name=f"{key} featured", isFeatured=True)
    page = anonymous.ok(f"{SF}/products", params={"productName": key, "pageSize": 10})
    assert [p["id"] for p in page["productContent"]] == [visible, featured]
    assert page["totalElements"] == 2
    # Not listed individually, but still reachable by slug.
    assert anonymous.ok(f"{SF}/product/{hb['slug']}")["id"] == hidden_listing
    assert storefront_status(anonymous, ub["slug"]) == 404


def test_featured_flag_controls_featured_listing(admin, anonymous):
    featured, fb = create_product(admin, isFeatured=True)
    plain, pb = create_product(admin)
    opt = create_option(admin)
    ids = [p["id"] for p in anonymous.ok(f"{SF}/products/featured", params={"pageSize": 100000})["productList"]]
    assert featured in ids and plain not in ids
    assert admin.put(f"{P}/{featured}", json=update_body(fb, opt, isFeatured=False)).status_code == 204
    assert admin.put(f"{P}/{plain}", json=update_body(pb, opt, isFeatured=True)).status_code == 204
    ids = [p["id"] for p in anonymous.ok(f"{SF}/products/featured", params={"pageSize": 100000})["productList"]]
    assert plain in ids and featured not in ids


# ---------------------------------------------------------------- access control

BACKOFFICE_READS = [
    P, "/product/backoffice/export/products", "/product/backoffice/product-options",
    "/product/backoffice/product-attribute-groups", "/product/backoffice/product-template",
]


@pytest.mark.parametrize("path", BACKOFFICE_READS)
def test_anonymous_reads_are_unauthorized(anonymous, path):
    assert anonymous.get(path).status_code == 401


@pytest.mark.parametrize("path", BACKOFFICE_READS)
def test_customer_reads_are_forbidden(customer, path):
    assert customer.get(path).status_code == 403


def test_anonymous_and_customer_cannot_create_products(anonymous, customer):
    body = product_body()
    assert anonymous.post(P, json=body).status_code in (401, 403)
    assert customer.post(P, json=body).status_code == 403
    assert anonymous.get(f"{SF}/product/{body['slug']}").status_code == 404


def test_customer_cannot_change_or_delete_products(admin, customer, anonymous):
    pid, body = create_product(admin)
    opt = create_option(admin)
    assert customer.put(f"{P}/{pid}", json=update_body(body, opt, name="hacked")).status_code == 403
    assert customer.delete(f"{P}/{pid}").status_code == 403
    assert anonymous.delete(f"{P}/{pid}").status_code in (401, 403)
    d = admin.ok(f"{P}/{pid}")
    assert d["name"] == body["name"] and d["isPublished"] is True


def test_invalid_token_is_unauthorized(http):
    assert http.get(P, headers={"Authorization": "Bearer not-a-token"}).status_code == 401
