"""Product catalogue: storefront product reads (lists, details, variations, related products)."""
import pytest

from conftest import unique

MISSING_ID = 999999999

SAMPLE_PRICES = {
    "iphone-15": ("iPhone 15", 799.0), "iphone-15-pro": ("iPhone 15 Pro", 899.0),
    "iphone-15-plus": ("iPhone 15 Plus", 859.0), "iphone-15-pro-max": ("iPhone 15 Pro Max", 1199.0),
    "laptop-dell-xps-14-9440": (None, 2299.0), "ipad-pro-11-m4": ("iPad Pro 11 M4", 949.0),
    "samsung-galaxy-tab-s9": (None, 559.0), "samsung-galaxy-z-fold6": (None, 2099.0),
    "macbook-pro-14-m3-pro": ("MacBook Pro 14 M3 Pro", 1699.0), "macbook-air-m2": ("MacBook Air M2", 729.0),
    "macbook-air-m3": ("MacBook Air M3", 1349.0), "samsung-galaxy-z-flip6": (None, 1099.0),
    "dell-inspiron-16-5640-laptop-16": (None, 584.0), "ipad-109-inch-10th-generation": (None, 349.0),
}


# ---------------------------------------------------------------- fixtures created through the backoffice

def new_brand(admin):
    r = admin.post("/product/backoffice/brands", json={"name": unique("Brand"), "slug": unique("brand"), "isPublish": True})
    assert r.status_code == 201, f"create brand: {r.status_code}"
    return r.json()


def new_category(admin, parent_id=None):
    body = {"name": unique("Cat"), "slug": unique("cat"), "displayOrder": 0, "isPublish": True, "parentId": parent_id}
    r = admin.post("/product/backoffice/categories", json=body)
    assert r.status_code == 201, f"create category: {r.status_code}"
    return r.json()


def product_body(**fields):
    name = fields.pop("name", unique("Prod"))
    body = {"name": name, "slug": name.lower(), "brandId": None, "categoryIds": [], "sku": unique("sku"),
            "gtin": unique("gtin"), "price": 100.0, "isAllowedToOrder": True, "isPublished": True,
            "isFeatured": False, "isVisibleIndividually": True, "stockTrackingEnabled": False,
            "length": 2.0, "width": 1.0, "height": 1.0, "weight": 1.0, "dimensionUnit": "CM",
            "metaTitle": "mt", "metaKeyword": "mk",
            "variations": [], "productOptionValues": [], "productOptionValueDisplays": [],
            "relatedProductIds": [], "productImageIds": []}
    body.update(fields)
    return body


def new_product(admin, **fields):
    body = product_body(**fields)
    r = admin.post("/product/backoffice/products", json=body)
    assert r.status_code == 201, f"create product: {r.status_code}"
    created = r.json()
    created["body"] = body
    return created


def new_product_with_variations(admin):
    r = admin.post("/product/backoffice/product-options", json={"name": unique("Color")})
    assert r.status_code == 201, f"create option: {r.status_code}"
    option = r.json()
    name = unique("Shirt")
    variations = [
        {"name": f"{name} Red", "slug": f"{name.lower()}-red", "sku": unique("sku"), "gtin": unique("gtin"),
         "price": 150.0, "optionValuesByOptionId": {str(option["id"]): "Red"}},
        {"name": f"{name} Blue", "slug": f"{name.lower()}-blue", "sku": unique("sku"), "gtin": unique("gtin"),
         "price": 160.0, "optionValuesByOptionId": {str(option["id"]): "Blue"}},
    ]
    product = new_product(
        admin, name=name, variations=variations,
        productOptionValues=[{"productOptionId": option["id"], "displayType": "text", "displayOrder": 1,
                              "value": ["Red", "Blue"]}],
        productOptionValueDisplays=[{"productOptionId": option["id"], "displayType": "text", "displayOrder": 1,
                                     "value": '["Red","Blue"]'}])
    return product, option, variations


def search(client, **params):
    return client.ok("/product/storefront/products", params=params)


def featured_slugs(client):
    slugs, page = [], 0
    while True:
        body = client.ok("/product/storefront/products/featured", params={"pageNo": page, "pageSize": 100})
        slugs += [p["slug"] for p in body["productList"]]
        if not body["productList"] or page + 1 >= body["totalPage"]:
            return slugs
        page += 1


# ---------------------------------------------------------------- sample catalogue

def test_sample_product_detail_by_slug(anonymous):
    d = anonymous.ok("/product/storefront/product/iphone-15")
    assert d["name"] == "iPhone 15"
    assert d["brandName"] == "Apple"
    assert sorted(d["productCategories"]) == ["Phone", "iPhone"]
    assert d["price"] == 799.0
    assert (d["isAllowedToOrder"], d["isPublished"], d["isFeatured"], d["hasOptions"]) == (True, True, True, False)
    assert d["thumbnailMediaUrl"].endswith("iphone15_thumbnail.jpg")
    assert sorted(u.rsplit("/", 1)[-1] for u in d["productImageMediaUrls"]) == [
        "iphone15_1.jpg", "iphone15_2.jpg", "iphone15_3.jpg", "iphone15_4.jpg"]


def test_sample_product_attribute_groups(anonymous):
    groups = {g["name"]: {v["name"]: v["value"] for v in g["productAttributeValues"]}
              for g in anonymous.ok("/product/storefront/product/iphone-15")["productAttributeGroups"]}
    assert set(groups) == {"General", "Screen", "Camera", "Connectivity", "Memory"}
    assert set(groups["General"]) == {"CPU", "GPU", "Power and Battery", "OS"}
    assert groups["Connectivity"] == {"Connector": "USB‑C"}
    assert groups["Memory"] == {"Capacity": "128GB, 256GB, 512GB"}
    assert groups["General"]["OS"] == "iOS 17, upgradable to iOS 18"


def test_sample_product_detail_by_id(anonymous):
    product_id = anonymous.ok("/product/storefront/product/iphone-15")["id"]
    d = anonymous.ok(f"/product/storefront/products/detail/{product_id}")
    assert d["id"] == product_id
    assert (d["name"], d["slug"], d["sku"], d["gtin"], d["price"]) == ("iPhone 15", "iphone-15", "IP15", "IP15", 799.0)
    assert d["brandName"] == "Apple"
    assert sorted(c["slug"] for c in d["categories"]) == ["iphone", "phone"]
    assert (d["isPublished"], d["isFeatured"], d["isVisible"], d["stockTrackingEnabled"]) == (True, True, True, False)
    assert d["variations"] == []
    assert d["thumbnail"]["url"].endswith("iphone15_thumbnail.jpg")
    assert len(d["productImages"]) == 4
    assert {a["nameProductAttribute"] for a in d["attributeValues"]} >= {"CPU", "GPU", "Connector", "Capacity"}


def test_sample_product_search_document(anonymous):
    product_id = anonymous.ok("/product/storefront/product/iphone-15")["id"]
    d = anonymous.ok(f"/product/storefront/products-es/{product_id}")
    assert (d["id"], d["name"], d["slug"], d["price"], d["brand"]) == (product_id, "iPhone 15", "iphone-15", 799.0, "Apple")
    assert (d["isPublished"], d["isVisibleIndividually"], d["isAllowedToOrder"], d["isFeatured"]) == (True,) * 4
    assert sorted(d["categories"]) == ["Phone", "iPhone"]
    assert len(d["attributes"]) == 12 and {"CPU", "OS", "Screen Size"} <= set(d["attributes"])
    assert isinstance(d["thumbnailMediaId"], int)


def test_sample_product_without_options_has_no_variations(anonymous):
    product_id = anonymous.ok("/product/storefront/product/iphone-15")["id"]
    assert anonymous.ok(f"/product/storefront/product-variations/{product_id}") == []
    assert anonymous.ok(f"/product/storefront/product-option-values/{product_id}") == []
    assert anonymous.ok(f"/product/storefront/product-option-combinations/{product_id}/values") == []


def test_slug_of_main_product(anonymous):
    product_id = anonymous.ok("/product/storefront/product/iphone-15")["id"]
    assert anonymous.ok(f"/product/storefront/productions/{product_id}/slug") == {
        "slug": "iphone-15", "productVariantId": None}


def test_sample_products_listed_with_prices(anonymous):
    body = search(anonymous, pageSize=1000)
    by_slug = {p["slug"]: p for p in body["productContent"]}
    for slug, (name, price) in SAMPLE_PRICES.items():
        assert by_slug[slug]["price"] == price
        if name:
            assert by_slug[slug]["name"] == name
    assert by_slug["iphone-15"]["thumbnailUrl"].endswith("iphone15_thumbnail.jpg")


def test_product_name_filter_is_case_insensitive(anonymous):
    body = search(anonymous, productName="IPHONE 15", pageSize=100)
    slugs = {p["slug"] for p in body["productContent"]}
    assert {"iphone-15", "iphone-15-pro", "iphone-15-plus", "iphone-15-pro-max"} <= slugs
    assert all("iphone 15" in p["name"].lower() for p in body["productContent"])


def test_category_filter(anonymous):
    body = search(anonymous, productName="iphone", categorySlug="iphone", pageSize=100)
    slugs = {p["slug"] for p in body["productContent"]}
    assert {"iphone-15", "iphone-15-pro", "iphone-15-pro-max"} <= slugs
    assert "iphone-15-plus" not in slugs


def test_price_range_filter(anonymous):
    body = search(anonymous, productName="iphone 15", startPrice=850, endPrice=900, pageSize=100)
    slugs = {p["slug"] for p in body["productContent"]}
    assert {"iphone-15-pro", "iphone-15-plus"} <= slugs
    assert "iphone-15" not in slugs and "iphone-15-pro-max" not in slugs
    assert all(850 <= p["price"] <= 900 for p in body["productContent"])


def test_list_featured_by_ids(anonymous):
    ids = {slug: anonymous.ok(f"/product/storefront/product/{slug}")["id"] for slug in ("iphone-15", "macbook-air-m2")}
    got = anonymous.ok("/product/storefront/products/list-featured", params={"productId": [*ids.values(), MISSING_ID]})
    assert sorted((p["slug"], p["name"], p["price"]) for p in got) == [
        ("iphone-15", "iPhone 15", 799.0), ("macbook-air-m2", "MacBook Air M2", 729.0)]
    assert all(p["thumbnailUrl"] for p in got)


def test_list_featured_requires_product_ids(anonymous):
    assert anonymous.get("/product/storefront/products/list-featured").status_code == 400


def test_featured_contains_sample_products(anonymous):
    assert set(SAMPLE_PRICES) <= set(featured_slugs(anonymous))


def test_featured_page_shape(anonymous):
    body = anonymous.ok("/product/storefront/products/featured", params={"pageNo": 0, "pageSize": 3})
    assert len(body["productList"]) == 3
    assert body["totalPage"] >= 5
    assert set(body["productList"][0]) == {"id", "name", "slug", "thumbnailUrl", "price"}
    assert anonymous.ok("/product/storefront/products/featured",
                        params={"pageNo": 100000, "pageSize": 3})["productList"] == []


def test_sample_related_products(anonymous):
    product_id = anonymous.ok("/product/storefront/product/samsung-galaxy-z-flip6")["id"]
    body = anonymous.ok(f"/product/storefront/products/related-products/{product_id}", params={"pageSize": 50})
    assert body["totalElements"] == 5
    assert len(body["productContent"]) == 5
    assert body["isLast"] is True


# ---------------------------------------------------------------- unknown products

@pytest.mark.parametrize("path", [
    "/product/storefront/products/detail/{id}", "/product/storefront/product-variations/{id}",
    "/product/storefront/product-option-values/{id}", "/product/storefront/product-option-combinations/{id}/values",
    "/product/storefront/productions/{id}/slug", "/product/storefront/products-es/{id}",
    "/product/storefront/products/related-products/{id}",
])
def test_unknown_product_id_is_not_found(anonymous, path):
    assert anonymous.get(path.format(id=MISSING_ID)).status_code == 404


def test_unknown_slug_is_not_found(anonymous):
    assert anonymous.get(f"/product/storefront/product/{unique('noslug')}").status_code == 404


# ---------------------------------------------------------------- products created in the backoffice

def test_created_product_is_visible_on_storefront(admin, anonymous):
    brand, parent = new_brand(admin), new_category(admin)
    child = new_category(admin, parent_id=parent["id"])
    p = new_product(admin, brandId=brand["id"], categoryIds=[parent["id"], child["id"]], price=123.5,
                    isFeatured=True, specification="spec")
    d = anonymous.ok(f"/product/storefront/product/{p['slug']}")
    assert d["id"] == p["id"] and d["name"] == p["name"]
    assert d["brandName"] == brand["name"]
    assert sorted(d["productCategories"]) == sorted([parent["name"], child["name"]])
    assert d["price"] == 123.5 and d["specification"] == "spec"
    assert (d["isAllowedToOrder"], d["isPublished"], d["isFeatured"], d["hasOptions"]) == (True, True, True, False)
    assert d["productAttributeGroups"] == [] and d["productImageMediaUrls"] == [] and d["thumbnailMediaUrl"] == ""
    assert search(anonymous, productName=p["name"])["productContent"] == [
        {"id": p["id"], "name": p["name"], "slug": p["slug"], "thumbnailUrl": "", "price": 123.5}]
    assert p["slug"] in featured_slugs(anonymous)


def test_created_product_detail_by_id(admin, anonymous):
    brand, cat = new_brand(admin), new_category(admin)
    p = new_product(admin, brandId=brand["id"], categoryIds=[cat["id"]], price=42.0)
    d = anonymous.ok(f"/product/storefront/products/detail/{p['id']}")
    b = p["body"]
    assert (d["name"], d["slug"], d["sku"], d["gtin"], d["price"]) == (b["name"], b["slug"], b["sku"], b["gtin"], 42.0)
    assert (d["brandId"], d["brandName"]) == (brand["id"], brand["name"])
    assert [c["id"] for c in d["categories"]] == [cat["id"]]
    assert (d["metaTitle"], d["metaKeyword"]) == ("mt", "mk")
    assert (d["isVisible"], d["isFeatured"]) == (True, False)
    assert d["thumbnail"] is None and d["productImages"] == [] and d["variations"] == []


@pytest.mark.quirk
def test_created_product_descriptions_are_swapped(admin, anonymous):
    p = new_product(admin, shortDescription="SHORT", description="LONG")
    d = anonymous.ok(f"/product/storefront/product/{p['slug']}")
    assert (d["shortDescription"], d["description"]) == ("LONG", "SHORT")


def test_created_product_search_document(admin, anonymous):
    brand, cat = new_brand(admin), new_category(admin)
    p = new_product(admin, brandId=brand["id"], categoryIds=[cat["id"]], price=10.0, isFeatured=True)
    assert anonymous.ok(f"/product/storefront/products-es/{p['id']}") == {
        "id": p["id"], "name": p["name"], "slug": p["slug"], "price": 10.0, "isPublished": True,
        "isVisibleIndividually": True, "isAllowedToOrder": True, "isFeatured": True, "thumbnailMediaId": None,
        "brand": brand["name"], "categories": [cat["name"]], "attributes": []}


def test_not_featured_product_is_not_in_featured_list(admin, anonymous):
    p = new_product(admin, isFeatured=False)
    assert p["slug"] not in featured_slugs(anonymous)


def test_unpublished_product_is_hidden(admin, anonymous):
    p = new_product(admin, isPublished=False, isFeatured=True)
    assert anonymous.get(f"/product/storefront/product/{p['slug']}").status_code == 404
    assert anonymous.get(f"/product/storefront/products/detail/{p['id']}").status_code == 404
    assert search(anonymous, productName=p["name"])["productContent"] == []
    assert p["slug"] not in featured_slugs(anonymous)


def test_unpublished_product_still_resolvable_by_id_endpoints(admin, anonymous):
    p = new_product(admin, isPublished=False)
    assert anonymous.ok(f"/product/storefront/products-es/{p['id']}")["isPublished"] is False
    assert anonymous.ok(f"/product/storefront/productions/{p['id']}/slug") == {"slug": p["slug"], "productVariantId": None}
    assert [x["slug"] for x in anonymous.ok("/product/storefront/products/list-featured",
                                            params={"productId": p["id"]})] == [p["slug"]]


def test_product_not_visible_individually_is_not_listed_but_has_detail(admin, anonymous):
    p = new_product(admin, isVisibleIndividually=False, isFeatured=True)
    assert anonymous.ok(f"/product/storefront/product/{p['slug']}")["name"] == p["name"]
    assert search(anonymous, productName=p["name"])["productContent"] == []
    assert p["slug"] not in featured_slugs(anonymous)


def test_deleted_product_disappears_from_storefront(admin, anonymous):
    cat = new_category(admin)
    p = new_product(admin, categoryIds=[cat["id"]])
    assert admin.delete(f"/product/backoffice/products/{p['id']}").status_code == 204
    assert anonymous.get(f"/product/storefront/product/{p['slug']}").status_code == 404
    assert anonymous.get(f"/product/storefront/products/detail/{p['id']}").status_code == 404
    assert search(anonymous, productName=p["name"])["productContent"] == []
    assert search(anonymous, productName=p["name"], categorySlug=cat["slug"])["productContent"] == []


def test_price_filter_bounds_are_inclusive(admin, anonymous):
    p = new_product(admin, price=250.0)
    name = p["name"]
    assert len(search(anonymous, productName=name, startPrice=250, endPrice=250)["productContent"]) == 1
    assert search(anonymous, productName=name, startPrice=250.01)["productContent"] == []
    assert search(anonymous, productName=name, endPrice=249.99)["productContent"] == []
    assert search(anonymous, productName=name, startPrice=300, endPrice=200)["productContent"] == []


def test_category_filter_on_created_product(admin, anonymous):
    cat, other = new_category(admin), new_category(admin)
    p = new_product(admin, categoryIds=[cat["id"]])
    assert [x["slug"] for x in search(anonymous, productName=p["name"], categorySlug=cat["slug"])["productContent"]] == [
        p["slug"]]
    assert search(anonymous, productName=p["name"], categorySlug=other["slug"])["productContent"] == []
    assert search(anonymous, productName=p["name"], categorySlug=unique("nocat"))["productContent"] == []


def test_product_list_default_paging(admin, anonymous):
    body = search(anonymous)
    assert body["pageNo"] == 0 and body["pageSize"] == 5
    assert set(body) == {"productContent", "pageNo", "pageSize", "totalElements", "totalPages", "isLast"}


def test_product_list_paging_over_own_products(admin, anonymous):
    tag = unique("Page")
    created = [new_product(admin, name=f"{tag}-{i}")["slug"] for i in range(3)]
    first = search(anonymous, productName=tag, pageNo=0, pageSize=2)
    second = search(anonymous, productName=tag, pageNo=1, pageSize=2)
    assert (first["totalElements"], first["totalPages"], first["isLast"]) == (3, 2, False)
    assert (second["pageNo"], second["isLast"]) == (1, True)
    assert [p["slug"] for p in first["productContent"] + second["productContent"]] == created


@pytest.mark.quirk
def test_product_in_two_categories_is_counted_twice_when_paging(admin, anonymous):
    a, b = new_category(admin), new_category(admin)
    p = new_product(admin, categoryIds=[a["id"], b["id"]])
    small = search(anonymous, productName=p["name"], pageSize=1)
    assert [x["slug"] for x in small["productContent"]] == [p["slug"]]
    assert (small["totalElements"], small["totalPages"], small["isLast"]) == (2, 2, False)
    big = search(anonymous, productName=p["name"], pageSize=5)
    assert (len(big["productContent"]), big["totalElements"]) == (1, 1)


@pytest.mark.quirk
def test_product_list_zero_page_size_is_server_error(anonymous):
    assert anonymous.get("/product/storefront/products", params={"pageSize": 0}).status_code == 500


# ---------------------------------------------------------------- related products

def test_related_products_of_created_product(admin, anonymous):
    r1, r2 = new_product(admin, price=11.0), new_product(admin, price=12.0)
    main = new_product(admin, relatedProductIds=[r1["id"], r2["id"]])
    body = anonymous.ok(f"/product/storefront/products/related-products/{main['id']}")
    assert (body["pageNo"], body["pageSize"], body["totalElements"], body["totalPages"], body["isLast"]) == (0, 5, 2, 1, True)
    assert sorted((p["slug"], p["price"]) for p in body["productContent"]) == sorted(
        [(r1["slug"], 11.0), (r2["slug"], 12.0)])


def test_product_without_relations_has_empty_related_page(admin, anonymous):
    p = new_product(admin)
    assert anonymous.ok(f"/product/storefront/products/related-products/{p['id']}") == {
        "productContent": [], "pageNo": 0, "pageSize": 5, "totalElements": 0, "totalPages": 0, "isLast": True}


@pytest.mark.quirk
def test_unpublished_related_products_are_hidden_but_still_counted(admin, anonymous):
    hidden, shown = new_product(admin, isPublished=False), new_product(admin)
    main = new_product(admin, relatedProductIds=[hidden["id"], shown["id"]])
    body = anonymous.ok(f"/product/storefront/products/related-products/{main['id']}")
    assert [p["slug"] for p in body["productContent"]] == [shown["slug"]]
    assert body["totalElements"] == 2


# ---------------------------------------------------------------- variations and options

def test_product_with_variations_detail(admin, anonymous):
    product, _, _ = new_product_with_variations(admin)
    assert anonymous.ok(f"/product/storefront/product/{product['slug']}")["hasOptions"] is True
    d = anonymous.ok(f"/product/storefront/products/detail/{product['id']}")
    assert sorted(v["price"] for v in d["variations"]) == [150.0, 160.0]


def test_storefront_variations(admin, anonymous):
    product, option, variations = new_product_with_variations(admin)
    got = anonymous.ok(f"/product/storefront/product-variations/{product['id']}")
    expected = {(v["name"], v["slug"], v["sku"], v["gtin"], v["price"]) for v in variations}
    assert {(v["name"], v["slug"], v["sku"], v["gtin"], v["price"]) for v in got} == expected
    by_slug = {v["slug"]: v for v in got}
    assert by_slug[variations[0]["slug"]]["options"] == {str(option["id"]): "Red"}
    assert by_slug[variations[1]["slug"]]["options"] == {str(option["id"]): "Blue"}
    assert all(v["thumbnail"] is None and v["productImages"] == [] for v in got)


def test_storefront_option_values_and_combinations(admin, anonymous):
    product, option, _ = new_product_with_variations(admin)
    values = anonymous.ok(f"/product/storefront/product-option-values/{product['id']}")
    assert [{k: v for k, v in x.items() if k != "id"} for x in values] == [
        {"productOptionId": option["id"], "productOptionValue": '["Red","Blue"]', "displayType": "text",
         "productOptionName": option["name"], "displayOrder": 1}]
    combos = anonymous.ok(f"/product/storefront/product-option-combinations/{product['id']}/values")
    assert sorted((c["productOptionId"], c["productOptionValue"], c["productOptionName"]) for c in combos) == [
        (option["id"], "Blue", option["name"]), (option["id"], "Red", option["name"])]


def test_variation_resolves_to_parent_slug(admin, anonymous):
    product, _, variations = new_product_with_variations(admin)
    for v in anonymous.ok(f"/product/storefront/product-variations/{product['id']}"):
        assert anonymous.ok(f"/product/storefront/productions/{v['id']}/slug") == {
            "slug": product["slug"], "productVariantId": v["id"]}


def test_variation_is_not_listed_individually(admin, anonymous):
    product, _, _ = new_product_with_variations(admin)
    assert [p["slug"] for p in search(anonymous, productName=product["name"])["productContent"]] == [product["slug"]]


def test_variation_has_own_detail_page(admin, anonymous):
    product, _, variations = new_product_with_variations(admin)
    d = anonymous.ok(f"/product/storefront/product/{variations[0]['slug']}")
    assert (d["name"], d["price"], d["hasOptions"], d["brandName"]) == (variations[0]["name"], 150.0, False, None)


# ---------------------------------------------------------------- public access

@pytest.mark.parametrize("path", [
    "/product/storefront/products", "/product/storefront/products/featured", "/product/storefront/product/iphone-15",
    "/product/storefront/categories", "/product/storefront/brands",
])
def test_storefront_is_public(anonymous, customer, path):
    assert anonymous.get(path).status_code == 200
    assert customer.get(path).status_code == 200
