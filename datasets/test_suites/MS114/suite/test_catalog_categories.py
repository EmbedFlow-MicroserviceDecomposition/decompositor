"""Product catalogue: category administration and how categories appear on the storefront."""
import pytest

from conftest import unique

MISSING_ID = 999999999


def new_category(admin, parent_id=None, **fields):
    body = {"name": unique("Cat"), "slug": unique("cat"), "displayOrder": 0, "isPublish": True}
    if parent_id is not None:
        body["parentId"] = parent_id
    body.update(fields)
    r = admin.post("/product/backoffice/categories", json=body)
    assert r.status_code == 201, f"create category: {r.status_code}"
    return r.json()


def new_product(admin, category_ids, **fields):
    name = unique("Prod")
    body = {"name": name, "slug": name.lower(), "categoryIds": category_ids, "sku": unique("sku"),
            "gtin": unique("gtin"), "price": 100.0, "isAllowedToOrder": True, "isPublished": True,
            "isFeatured": False, "isVisibleIndividually": True, "stockTrackingEnabled": False,
            "length": 2.0, "width": 1.0, "height": 1.0, "weight": 1.0, "dimensionUnit": "CM",
            "variations": [], "productOptionValues": [], "productOptionValueDisplays": [],
            "relatedProductIds": [], "productImageIds": []}
    body.update(fields)
    r = admin.post("/product/backoffice/products", json=body)
    assert r.status_code == 201, f"create product: {r.status_code}"
    return r.json()


def put_body(category, **changes):
    body = {"name": category["name"], "slug": category["slug"], "description": category["description"],
            "parentId": category["parentId"] or None, "metaKeywords": category["metaKeywords"],
            "metaDescription": category["metaDescription"], "displayOrder": category["displayOrder"],
            "isPublish": category["isPublish"]}
    body.update(changes)
    return body


def listed(client, name):
    return client.ok("/product/storefront/categories", params={"categoryName": name})


# ---------------------------------------------------------------- sample data on the storefront

SAMPLE_TREE = {  # slug: (name, parent slug)
    "phone": ("Phone", None), "tablet": ("Tablet", None), "laptop": ("Laptop", None),
    "galaxy": ("Galaxy", "phone"), "iphone": ("iPhone", "phone"), "workstation": ("Workstation", "laptop"),
    "ipad": ("iPad", "tablet"), "galaxy-tab": ("Galaxy Tab", "tablet"), "macbook": ("Macbook", "laptop"),
}


def test_storefront_lists_sample_category_tree(anonymous):
    cats = {c["slug"]: c for c in anonymous.ok("/product/storefront/categories")}
    for slug, (name, parent) in SAMPLE_TREE.items():
        assert cats[slug]["name"] == name
        expected_parent = -1 if parent is None else cats[parent]["id"]
        assert cats[slug]["parentId"] == expected_parent


def test_sample_category_has_image(anonymous):
    cats = {c["slug"]: c for c in anonymous.ok("/product/storefront/categories")}
    assert cats["phone"]["categoryImage"]["url"].endswith("phone_category.jpg")
    assert cats["iphone"]["categoryImage"]["url"].endswith("iphone_category.png")
    assert isinstance(cats["phone"]["categoryImage"]["id"], int)


def test_storefront_category_name_filter_is_case_insensitive_substring(anonymous):
    cats = anonymous.ok("/product/storefront/categories", params={"categoryName": "GALAXY"})
    assert {"galaxy", "galaxy-tab"} <= {c["slug"] for c in cats}
    assert all("galaxy" in c["name"].lower() for c in cats)


def test_products_of_sample_category(anonymous):
    body = anonymous.ok("/product/storefront/category/iphone/products", params={"pageSize": 100})
    slugs = {p["slug"] for p in body["productContent"]}
    assert {"iphone-15", "iphone-15-pro", "iphone-15-pro-max"} <= slugs
    assert "iphone-15-plus" not in slugs
    iphone = next(p for p in body["productContent"] if p["slug"] == "iphone-15")
    assert iphone["name"] == "iPhone 15"
    assert iphone["thumbnailUrl"].endswith("iphone15_thumbnail.jpg")


def test_category_products_default_page_size_is_two(anonymous):
    body = anonymous.ok("/product/storefront/category/laptop/products")
    assert body["pageNo"] == 0
    assert body["pageSize"] == 2
    assert len(body["productContent"]) == 2
    assert body["totalElements"] >= 4
    assert body["isLast"] is False


def test_products_of_unknown_category_is_not_found(anonymous):
    assert anonymous.get(f"/product/storefront/category/{unique('nocat')}/products").status_code == 404


def test_category_suggestions_respect_limit(anonymous):
    assert len(anonymous.ok("/product/storefront/categories/suggestions", params={"limit": 2})) == 2
    names = anonymous.ok("/product/storefront/categories/suggestions", params={"limit": 1000})
    assert {"Phone", "Laptop", "iPhone", "Macbook"} <= set(names)
    assert len(names) == len(set(names))


def test_category_suggestions_include_only_categories_with_products(admin, anonymous):
    used, unused = new_category(admin), new_category(admin)
    new_product(admin, [used["id"]])
    names = anonymous.ok("/product/storefront/categories/suggestions", params={"limit": 100000})
    assert used["name"] in names
    assert unused["name"] not in names


# ---------------------------------------------------------------- create / read

def test_create_category_echoes_all_fields(admin):
    parent = new_category(admin)
    body = {"name": unique("Cat"), "slug": unique("cat"), "description": "Desc", "parentId": parent["id"],
            "metaKeywords": "k1,k2", "metaDescription": "Meta", "displayOrder": 7, "isPublish": True}
    r = admin.post("/product/backoffice/categories", json=body)
    assert r.status_code == 201
    got = r.json()
    assert r.headers.get("location", "").endswith(f"/categories/{got['id']}")
    expected = dict(body, id=got["id"], categoryImage=None)
    assert got == expected
    assert admin.ok(f"/product/backoffice/categories/{got['id']}") == expected


def test_root_category_parent_is_zero_in_detail_and_minus_one_in_lists(admin, anonymous):
    cat = new_category(admin)
    assert cat["parentId"] == 0
    assert admin.ok(f"/product/backoffice/categories/{cat['id']}")["parentId"] == 0
    assert listed(anonymous, cat["name"]) == [
        {"id": cat["id"], "name": cat["name"], "slug": cat["slug"], "parentId": -1, "categoryImage": None}]


def test_child_category_lists_its_parent(admin, anonymous):
    parent = new_category(admin)
    child = new_category(admin, parent_id=parent["id"])
    assert child["parentId"] == parent["id"]
    assert listed(anonymous, child["name"])[0]["parentId"] == parent["id"]
    assert admin.ok("/product/backoffice/categories", params={"categoryName": child["name"]})[0]["parentId"] == parent["id"]


def test_minimal_category_has_null_optional_fields(admin):
    r = admin.post("/product/backoffice/categories",
                   json={"name": unique("Cat"), "slug": unique("cat"), "displayOrder": 0})
    assert r.status_code == 201
    got = r.json()
    for field in ("description", "metaKeywords", "metaDescription", "isPublish", "categoryImage"):
        assert got[field] is None


def test_category_with_image_exposes_image_url(admin, anonymous):
    phone = next(c for c in anonymous.ok("/product/storefront/categories") if c["slug"] == "phone")
    image_id = phone["categoryImage"]["id"]
    cat = new_category(admin, imageId=image_id)
    detail = admin.ok(f"/product/backoffice/categories/{cat['id']}")
    assert detail["categoryImage"]["id"] == image_id
    assert detail["categoryImage"]["url"].endswith("phone_category.jpg")
    assert listed(anonymous, cat["name"])[0]["categoryImage"] == detail["categoryImage"]


@pytest.mark.quirk
def test_storefront_lists_unpublished_categories(admin, anonymous):
    cat = new_category(admin, isPublish=False)
    assert [c["id"] for c in listed(anonymous, cat["name"])] == [cat["id"]]


def test_categories_by_ids_skips_unknown_ids(admin):
    a, b = new_category(admin), new_category(admin)
    got = admin.ok("/product/backoffice/categories/by-ids", params={"ids": [a["id"], b["id"], MISSING_ID]})
    assert sorted(c["id"] for c in got) == sorted([a["id"], b["id"]])
    assert {c["name"] for c in got} == {a["name"], b["name"]}


def test_get_unknown_category_is_not_found(admin):
    assert admin.get(f"/product/backoffice/categories/{MISSING_ID}").status_code == 404


# ---------------------------------------------------------------- validation

@pytest.mark.parametrize("override", [{"name": ""}, {"name": "  "}, {"slug": ""}, {"slug": None}],
                         ids=["empty-name", "blank-name", "empty-slug", "null-slug"])
def test_create_category_rejects_blank_name_or_slug(admin, override):
    body = {"name": unique("Cat"), "slug": unique("cat"), "displayOrder": 0}
    body.update(override)
    assert admin.post("/product/backoffice/categories", json=body).status_code == 400


def test_create_category_with_duplicate_name_is_rejected(admin):
    cat = new_category(admin)
    r = admin.post("/product/backoffice/categories", json={"name": cat["name"], "slug": unique("c"), "displayOrder": 0})
    assert r.status_code == 400
    assert len(listed(admin, cat["name"])) == 1


def test_create_category_with_unknown_parent_is_rejected(admin):
    name = unique("Cat")
    r = admin.post("/product/backoffice/categories",
                   json={"name": name, "slug": unique("c"), "displayOrder": 0, "parentId": MISSING_ID})
    assert r.status_code == 400
    assert listed(admin, name) == []


def test_category_name_length_boundary(admin):
    ok_name = unique("c") + "x" * 243
    assert len(ok_name) == 255
    r = admin.post("/product/backoffice/categories", json={"name": ok_name, "slug": unique("c"), "displayOrder": 0})
    assert r.status_code == 201
    r = admin.post("/product/backoffice/categories",
                   json={"name": ok_name + "y", "slug": unique("c"), "displayOrder": 0})
    assert r.status_code == 400


def test_negative_display_order_is_accepted(admin):
    assert new_category(admin, displayOrder=-1)["displayOrder"] == -1


@pytest.mark.quirk
def test_create_category_without_display_order_fails_but_is_saved(admin, anonymous):
    name = unique("Cat")
    r = admin.post("/product/backoffice/categories", json={"name": name, "slug": unique("cat")})
    assert r.status_code == 500
    assert [c["name"] for c in listed(anonymous, name)] == [name]


@pytest.mark.quirk
def test_duplicate_category_slug_breaks_category_product_listing(admin, anonymous):
    cat = new_category(admin)
    new_category(admin, slug=cat["slug"])
    assert anonymous.get(f"/product/storefront/category/{cat['slug']}/products").status_code == 500


# ---------------------------------------------------------------- update

def test_update_category_replaces_fields(admin):
    parent = new_category(admin)
    cat = new_category(admin, description="old", metaKeywords="old", metaDescription="old")
    changes = {"name": unique("Renamed"), "slug": unique("renamed"), "description": "new", "parentId": parent["id"],
               "metaKeywords": "nk", "metaDescription": "nd", "displayOrder": 5, "isPublish": False}
    assert admin.put(f"/product/backoffice/categories/{cat['id']}", json=changes).status_code == 204
    assert admin.ok(f"/product/backoffice/categories/{cat['id']}") == dict(changes, id=cat["id"], categoryImage=None)


def test_update_category_omitting_optional_fields_clears_them(admin):
    parent = new_category(admin)
    cat = new_category(admin, parent_id=parent["id"], description="d", metaKeywords="k", metaDescription="m")
    r = admin.put(f"/product/backoffice/categories/{cat['id']}",
                  json={"name": cat["name"], "slug": cat["slug"], "displayOrder": 1})
    assert r.status_code == 204
    detail = admin.ok(f"/product/backoffice/categories/{cat['id']}")
    assert detail["parentId"] == 0
    assert detail["description"] is None and detail["metaKeywords"] is None and detail["isPublish"] is None


def test_update_category_to_another_categorys_name_is_rejected(admin):
    a, b = new_category(admin), new_category(admin)
    r = admin.put(f"/product/backoffice/categories/{b['id']}", json=put_body(b, name=a["name"]))
    assert r.status_code == 400
    assert admin.ok(f"/product/backoffice/categories/{b['id']}")["name"] == b["name"]


def test_category_cannot_be_its_own_parent(admin):
    cat = new_category(admin)
    r = admin.put(f"/product/backoffice/categories/{cat['id']}", json=put_body(cat, parentId=cat["id"]))
    assert r.status_code == 400
    assert admin.ok(f"/product/backoffice/categories/{cat['id']}")["parentId"] == 0


def test_category_cannot_be_moved_under_its_descendant(admin):
    root = new_category(admin)
    child = new_category(admin, parent_id=root["id"])
    grandchild = new_category(admin, parent_id=child["id"])
    r = admin.put(f"/product/backoffice/categories/{root['id']}", json=put_body(root, parentId=grandchild["id"]))
    assert r.status_code == 400
    assert admin.ok(f"/product/backoffice/categories/{root['id']}")["parentId"] == 0


def test_update_category_with_unknown_parent_is_rejected(admin):
    cat = new_category(admin)
    r = admin.put(f"/product/backoffice/categories/{cat['id']}", json=put_body(cat, parentId=MISSING_ID))
    assert r.status_code == 400


def test_update_unknown_category_is_not_found(admin):
    r = admin.put(f"/product/backoffice/categories/{MISSING_ID}",
                  json={"name": unique("Cat"), "slug": unique("cat"), "displayOrder": 0})
    assert r.status_code == 404


def test_renamed_category_is_shown_on_storefront(admin, anonymous):
    cat = new_category(admin)
    product = new_product(admin, [cat["id"]])
    name, slug = unique("Renamed"), unique("renamed")
    assert admin.put(f"/product/backoffice/categories/{cat['id']}",
                     json=put_body(cat, name=name, slug=slug)).status_code == 204
    assert anonymous.ok(f"/product/storefront/product/{product['slug']}")["productCategories"] == [name]
    assert [p["slug"] for p in anonymous.ok(f"/product/storefront/category/{slug}/products")["productContent"]] == [
        product["slug"]]
    assert anonymous.get(f"/product/storefront/category/{cat['slug']}/products").status_code == 404


# ---------------------------------------------------------------- category products

def test_category_products_paging(admin, anonymous):
    cat = new_category(admin)
    created = {new_product(admin, [cat["id"]])["slug"] for _ in range(3)}
    path = f"/product/storefront/category/{cat['slug']}/products"
    seen = []
    for page in range(2):
        body = anonymous.ok(path, params={"pageNo": page, "pageSize": 2})
        assert body["pageNo"] == page and body["pageSize"] == 2
        assert body["totalElements"] == 3 and body["totalPages"] == 2
        assert body["isLast"] is (page == 1)
        seen += [p["slug"] for p in body["productContent"]]
    assert sorted(seen) == sorted(created)
    assert anonymous.ok(path, params={"pageNo": 5, "pageSize": 2})["productContent"] == []


def test_category_product_entries_have_thumbnail_fields(admin, anonymous):
    cat = new_category(admin)
    product = new_product(admin, [cat["id"]])
    body = anonymous.ok(f"/product/storefront/category/{cat['slug']}/products")
    assert body["productContent"] == [
        {"id": product["id"], "name": product["name"], "slug": product["slug"], "thumbnailUrl": ""}]


@pytest.mark.quirk
def test_category_products_include_unpublished_products(admin, anonymous):
    cat = new_category(admin)
    product = new_product(admin, [cat["id"]], isPublished=False)
    body = anonymous.ok(f"/product/storefront/category/{cat['slug']}/products")
    assert [p["slug"] for p in body["productContent"]] == [product["slug"]]


def test_backoffice_category_products_matches_storefront(admin, anonymous):
    cat = new_category(admin)
    new_product(admin, [cat["id"]])
    path = f"/category/{cat['slug']}/products"
    assert admin.ok("/product/backoffice" + path) == anonymous.ok("/product/storefront" + path)


# ---------------------------------------------------------------- delete

def test_delete_empty_category(admin, anonymous):
    cat = new_category(admin)
    assert admin.delete(f"/product/backoffice/categories/{cat['id']}").status_code == 204
    assert admin.get(f"/product/backoffice/categories/{cat['id']}").status_code == 404
    assert listed(anonymous, cat["name"]) == []
    assert anonymous.get(f"/product/storefront/category/{cat['slug']}/products").status_code == 404


@pytest.mark.quirk
def test_delete_unknown_category_is_bad_request(admin):
    assert admin.delete(f"/product/backoffice/categories/{MISSING_ID}").status_code == 400


def test_category_with_children_cannot_be_deleted(admin):
    parent = new_category(admin)
    child = new_category(admin, parent_id=parent["id"])
    assert admin.delete(f"/product/backoffice/categories/{parent['id']}").status_code == 400
    assert admin.delete(f"/product/backoffice/categories/{child['id']}").status_code == 204
    assert admin.delete(f"/product/backoffice/categories/{parent['id']}").status_code == 204


def test_category_with_products_cannot_be_deleted(admin):
    cat = new_category(admin)
    product = new_product(admin, [cat["id"]])
    assert admin.delete(f"/product/backoffice/categories/{cat['id']}").status_code == 400
    assert admin.delete(f"/product/backoffice/products/{product['id']}").status_code == 204
    assert admin.delete(f"/product/backoffice/categories/{cat['id']}").status_code == 400
    assert admin.ok(f"/product/backoffice/categories/{cat['id']}")["name"] == cat["name"]


# ---------------------------------------------------------------- authorization

READS = ["/product/backoffice/categories", "/product/backoffice/categories/1",
         "/product/backoffice/categories/by-ids?ids=1", "/product/backoffice/category/phone/products"]


@pytest.mark.parametrize("path", READS)
def test_backoffice_category_reads_require_login(anonymous, path):
    assert anonymous.get(path).status_code == 401


@pytest.mark.parametrize("path", READS)
def test_backoffice_category_reads_forbidden_for_customer(customer, path):
    assert customer.get(path).status_code == 403


def test_backoffice_category_writes_rejected_for_anonymous_and_customer(admin, anonymous, customer):
    cat = new_category(admin)
    body = {"name": unique("Cat"), "slug": unique("cat"), "displayOrder": 0}
    for caller, allowed in ((anonymous, (401, 403)), (customer, (403,))):
        assert caller.post("/product/backoffice/categories", json=body).status_code in allowed
        assert caller.put(f"/product/backoffice/categories/{cat['id']}", json=body).status_code in allowed
        assert caller.delete(f"/product/backoffice/categories/{cat['id']}").status_code in allowed
    assert admin.ok(f"/product/backoffice/categories/{cat['id']}") == cat
    assert listed(admin, body["name"]) == []


def test_storefront_category_endpoints_are_public_for_customers(customer):
    assert customer.get("/product/storefront/categories").status_code == 200
    assert customer.get("/product/storefront/categories/suggestions").status_code == 200
    assert customer.get("/product/storefront/category/phone/products").status_code == 200
