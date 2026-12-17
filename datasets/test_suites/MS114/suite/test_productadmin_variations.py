"""Product backoffice: product options, option values and product variations."""
import pytest

from conftest import unique

P = "/product/backoffice/products"
SF = "/product/storefront"
OPT = "/product/backoffice/product-options"


# ---------------------------------------------------------------- helpers

def create_option(admin, name=None):
    r = admin.post(OPT, json={"name": name or f"PA option {unique()}"})
    assert r.status_code == 201
    return r.json()


def base_body(**overrides):
    key = unique("pav")
    body = {
        "name": f"PAV {key}", "slug": key, "sku": f"sku-{key}", "gtin": f"gtin-{key}", "price": 50.0,
        "isAllowedToOrder": True, "isPublished": True, "isFeatured": False, "isVisibleIndividually": True,
        "stockTrackingEnabled": True, "length": 2.0, "width": 1.0, "height": 1.0, "weight": 1.0,
        "dimensionUnit": "CM", "categoryIds": [], "productImageIds": [], "relatedProductIds": [],
        "variations": [], "productOptionValues": [], "productOptionValueDisplays": [],
    }
    body.update(overrides)
    return body


def variation(body, suffix, price, options):
    return {"name": f"{body['name']} {suffix}", "slug": f"{body['slug']}-{suffix}", "sku": f"{body['sku']}-{suffix}",
            "gtin": f"{body['gtin']}-{suffix}", "price": price,
            "optionValuesByOptionId": {str(k): v for k, v in options.items()}}


def body_with_variations(color, size):
    """Parent with Color (Red, Blue) and Size (M), and two variations: Red/M and Blue/M."""
    body = base_body()
    body["productOptionValues"] = [
        {"productOptionId": color, "displayType": "color", "displayOrder": 1, "value": ["Red", "Blue"]},
        {"productOptionId": size, "displayType": "text", "displayOrder": 2, "value": ["M"]},
    ]
    body["productOptionValueDisplays"] = [
        {"productOptionId": color, "displayType": "color", "displayOrder": 1, "value": '["Red","Blue"]'},
        {"productOptionId": size, "displayType": "text", "displayOrder": 2, "value": '["M"]'},
    ]
    body["variations"] = [variation(body, "red", 51.0, {color: "Red", size: "M"}),
                          variation(body, "blue", 52.0, {color: "Blue", size: "M"})]
    return body


@pytest.fixture
def options(admin):
    return create_option(admin)["id"], create_option(admin)["id"]


@pytest.fixture
def parent(admin, options):
    color, size = options
    body = body_with_variations(color, size)
    r = admin.post(P, json=body)
    assert r.status_code == 201
    return r.json()["id"], body, color, size


def by_slug(rows):
    return {r["slug"]: r for r in rows}


# ---------------------------------------------------------------- product options

def test_create_and_get_option(admin):
    name = f"PA option {unique()}"
    r = admin.post(OPT, json={"name": name})
    assert r.status_code == 201
    created = r.json()
    assert created["name"] == name
    assert admin.ok(f"{OPT}/{created['id']}") == {"id": created["id"], "name": name}
    assert {"id": created["id"], "name": name} in admin.ok(OPT)


@pytest.mark.parametrize("body", [{"name": ""}, {"name": "  "}, {}], ids=["empty", "blank", "missing"])
def test_create_option_rejects_blank_name(admin, body):
    assert admin.post(OPT, json=body).status_code == 400


def test_option_name_must_be_unique(admin):
    first = create_option(admin)
    assert admin.post(OPT, json={"name": first["name"]}).status_code == 400
    other = create_option(admin)
    assert admin.put(f"{OPT}/{other['id']}", json={"name": first["name"]}).status_code == 400
    assert admin.ok(f"{OPT}/{other['id']}")["name"] == other["name"]


def test_update_option(admin):
    opt = create_option(admin)
    assert admin.put(f"{OPT}/{opt['id']}", json={"name": opt["name"]}).status_code == 204
    new = opt["name"] + " renamed"
    assert admin.put(f"{OPT}/{opt['id']}", json={"name": new}).status_code == 204
    assert admin.ok(f"{OPT}/{opt['id']}")["name"] == new
    assert admin.put(f"{OPT}/{opt['id']}", json={"name": ""}).status_code == 400


def test_unknown_option_is_404(admin):
    assert admin.get(f"{OPT}/987654321").status_code == 404
    assert admin.put(f"{OPT}/987654321", json={"name": unique()}).status_code == 404


def test_delete_option(admin):
    opt = create_option(admin)
    assert admin.delete(f"{OPT}/{opt['id']}").status_code == 204
    assert admin.get(f"{OPT}/{opt['id']}").status_code == 404
    assert opt["id"] not in [o["id"] for o in admin.ok(OPT)]


@pytest.mark.quirk
def test_delete_missing_option_is_204(admin):
    opt = create_option(admin)
    assert admin.delete(f"{OPT}/{opt['id']}").status_code == 204
    assert admin.delete(f"{OPT}/{opt['id']}").status_code == 204
    assert admin.delete(f"{OPT}/987654321").status_code == 204


def test_option_in_use_cannot_be_deleted(admin, parent):
    _, _, color, _ = parent
    assert admin.delete(f"{OPT}/{color}").status_code == 400
    assert admin.get(f"{OPT}/{color}").status_code == 200


def test_option_paging(admin):
    create_option(admin)
    page = admin.ok(f"{OPT}/paging", params={"pageNo": 0, "pageSize": 2})
    assert (page["pageNo"], page["pageSize"]) == (0, 2)
    assert len(page["productOptionContent"]) == 2
    assert page["totalPages"] == -(-page["totalElements"] // 2)
    assert page["isLast"] is (page["totalPages"] <= 1)
    default = admin.ok(f"{OPT}/paging")
    assert default["pageSize"] == 10
    beyond = admin.ok(f"{OPT}/paging", params={"pageNo": 100000, "pageSize": 2})
    assert beyond["productOptionContent"] == [] and beyond["isLast"] is True


# ---------------------------------------------------------------- variations

def test_create_product_with_variations(admin, anonymous, parent):
    pid, body, color, size = parent
    rows = by_slug(admin.ok(f"/product/backoffice/product-variations/{pid}"))
    assert set(rows) == {body["slug"] + "-red", body["slug"] + "-blue"}
    red = rows[body["slug"] + "-red"]
    assert red["name"] == body["name"] + " red"
    assert red["sku"] == body["sku"] + "-red"
    assert red["gtin"] == body["gtin"] + "-red"
    assert red["price"] == 51.0
    assert red["thumbnail"] is None and red["productImages"] == []
    assert red["options"] == {str(color): "Red", str(size): "M"}
    assert rows[body["slug"] + "-blue"]["options"] == {str(color): "Blue", str(size): "M"}
    assert anonymous.ok(f"{SF}/product/{body['slug']}")["hasOptions"] is True
    sf = by_slug(anonymous.ok(f"{SF}/product-variations/{pid}"))
    assert set(sf) == set(rows)


def test_variation_is_a_child_product(admin, anonymous, parent):
    pid, body, _, _ = parent
    red = by_slug(admin.ok(f"/product/backoffice/product-variations/{pid}"))[body["slug"] + "-red"]
    d = admin.ok(f"{P}/{red['id']}")
    assert d["parentId"] == pid
    assert d["isPublished"] is True
    assert d["isVisible"] is False
    assert d["price"] == 51.0
    s = anonymous.ok(f"{SF}/product/{body['slug']}-red")
    assert (s["id"], s["price"], s["hasOptions"]) == (red["id"], 51.0, False)
    assert anonymous.ok(f"{SF}/productions/{red['id']}/slug") == {"slug": body["slug"], "productVariantId": red["id"]}
    assert anonymous.ok(f"{SF}/productions/{pid}/slug") == {"slug": body["slug"], "productVariantId": None}
    rows = admin.ok(f"{P}/by-ids", params={"ids": [red["id"]]})
    assert rows[0]["parentId"] == pid and rows[0]["isVisibleIndividually"] is False


def test_variations_are_not_listed_individually(admin, anonymous, parent):
    pid, body, _, _ = parent
    page = anonymous.ok(f"{SF}/products", params={"productName": body["name"], "pageSize": 10})
    assert [p["id"] for p in page["productContent"]] == [pid]


def test_option_values_and_combinations_on_storefront(anonymous, parent):
    pid, body, color, size = parent
    values = anonymous.ok(f"{SF}/product-option-values/{pid}")
    got = sorted((v["productOptionId"], v["productOptionValue"], v["displayType"], v["displayOrder"])
                 for v in values)
    assert got == sorted([(color, '["Red","Blue"]', "color", 1), (size, '["M"]', "text", 2)])
    combos = anonymous.ok(f"{SF}/product-option-combinations/{pid}/values")
    assert sorted((c["productOptionId"], c["productOptionValue"]) for c in combos) == sorted(
        [(color, "Red"), (color, "Blue"), (size, "M")])


def test_backoffice_option_values_list_contains_product_values(admin, parent):
    pid, _, color, size = parent
    mine = [v for v in admin.ok("/product/backoffice/product-option-values") if v["productId"] == pid]
    assert sorted((v["productOption"]["id"], v["value"]) for v in mine) == sorted(
        [(color, '["Red","Blue"]'), (size, '["M"]')])


def test_update_variation_and_add_new_one(admin, anonymous, parent):
    pid, body, color, size = parent
    rows = by_slug(admin.ok(f"/product/backoffice/product-variations/{pid}"))
    red, blue = rows[body["slug"] + "-red"], rows[body["slug"] + "-blue"]
    new = dict(body)
    keep_red = variation(body, "red", 60.0, {color: "Red", size: "M"})
    keep_red.update(id=red["id"], name="Red renamed")
    keep_blue = variation(body, "blue", 52.0, {color: "Blue", size: "M"})
    keep_blue["id"] = blue["id"]
    new["variations"] = [keep_red, keep_blue, variation(body, "green", 53.0, {color: "Green", size: "M"})]
    assert admin.put(f"{P}/{pid}", json=new).status_code == 204
    rows = by_slug(admin.ok(f"/product/backoffice/product-variations/{pid}"))
    assert set(rows) == {body["slug"] + s for s in ("-red", "-blue", "-green")}
    assert rows[body["slug"] + "-red"]["id"] == red["id"]
    assert (rows[body["slug"] + "-red"]["name"], rows[body["slug"] + "-red"]["price"]) == ("Red renamed", 60.0)
    assert rows[body["slug"] + "-green"]["options"] == {str(color): "Green", str(size): "M"}
    assert anonymous.ok(f"{SF}/product/{body['slug']}-green")["price"] == 53.0


def test_delete_variation(admin, anonymous, parent):
    pid, body, _, _ = parent
    rows = by_slug(admin.ok(f"/product/backoffice/product-variations/{pid}"))
    red = rows[body["slug"] + "-red"]
    assert admin.delete(f"{P}/{red['id']}").status_code == 204
    assert set(by_slug(admin.ok(f"/product/backoffice/product-variations/{pid}"))) == {body["slug"] + "-blue"}
    assert anonymous.get(f"{SF}/product/{body['slug']}-red").status_code == 404
    assert anonymous.get(f"{SF}/product/{body['slug']}").status_code == 200


@pytest.mark.quirk
def test_unpublishing_parent_leaves_variations_published(admin, anonymous, parent):
    pid, body, _, _ = parent
    assert admin.delete(f"{P}/{pid}").status_code == 204
    assert anonymous.get(f"{SF}/product/{body['slug']}").status_code == 404
    assert anonymous.get(f"{SF}/product/{body['slug']}-red").status_code == 200
    assert len(admin.ok(f"/product/backoffice/product-variations/{pid}")) == 2


def test_product_without_options_has_no_variations(admin):
    r = admin.post(P, json=base_body())
    assert r.status_code == 201
    assert admin.ok(f"/product/backoffice/product-variations/{r.json()['id']}") == []


def test_variations_of_unknown_product_is_404(admin):
    assert admin.get("/product/backoffice/product-variations/987654321").status_code == 404


@pytest.mark.quirk
def test_variations_without_option_values_are_ignored(admin, anonymous, options):
    color, size = options
    body = body_with_variations(color, size)
    body["productOptionValues"] = []
    r = admin.post(P, json=body)
    assert r.status_code == 201
    assert admin.ok(f"/product/backoffice/product-variations/{r.json()['id']}") == []
    assert anonymous.get(f"{SF}/product/{body['slug']}-red").status_code == 404
    assert anonymous.ok(f"{SF}/product/{body['slug']}")["hasOptions"] is False


def test_variation_with_option_not_on_product_is_rejected(admin, anonymous, options):
    color, size = options
    other = create_option(admin)["id"]
    body = body_with_variations(color, size)
    body["variations"][0]["optionValuesByOptionId"] = {str(other): "X"}
    assert admin.post(P, json=body).status_code == 400
    assert anonymous.get(f"{SF}/product/{body['slug']}").status_code == 404


def test_unknown_product_option_is_rejected(admin, anonymous):
    body = body_with_variations(987654321, 987654322)
    assert admin.post(P, json=body).status_code == 400
    assert anonymous.get(f"{SF}/product/{body['slug']}").status_code == 404


@pytest.mark.parametrize("case", ["slug-twice", "sku-of-parent", "gtin-of-parent", "slug-of-other-product"])
def test_duplicate_variation_identifiers_are_rejected(admin, anonymous, options, case):
    color, size = options
    body = body_with_variations(color, size)
    red, blue = body["variations"]
    if case == "slug-twice":
        blue["slug"] = red["slug"].upper()
    elif case == "sku-of-parent":
        blue["sku"] = body["sku"]
    elif case == "gtin-of-parent":
        blue["gtin"] = body["gtin"]
    else:
        other = base_body()
        assert admin.post(P, json=other).status_code == 201
        blue["slug"] = other["slug"]
    assert admin.post(P, json=body).status_code == 400
    assert anonymous.get(f"{SF}/product/{body['slug']}").status_code == 404
