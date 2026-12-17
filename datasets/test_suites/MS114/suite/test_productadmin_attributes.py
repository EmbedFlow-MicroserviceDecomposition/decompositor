"""Product backoffice: attribute groups, attributes, product attribute values and product templates."""
import pytest

from conftest import unique

P = "/product/backoffice/products"
SF = "/product/storefront"
GRP = "/product/backoffice/product-attribute-groups"
ATTR = "/product/backoffice/product-attribute"
VAL = "/product/backoffice/product-attribute-value"
TPL = "/product/backoffice/product-template"


# ---------------------------------------------------------------- helpers

def create_group(admin):
    name = f"PA group {unique()}"
    r = admin.post(GRP, json={"name": name})
    assert r.status_code == 201
    return r.json()


def create_attribute(admin, group_id=None):
    name = f"PA attr {unique()}"
    body = {"name": name}
    if group_id is not None:
        body["productAttributeGroupId"] = group_id
    r = admin.post(ATTR, json=body)
    assert r.status_code == 201
    return r.json()


def create_product(admin):
    key = unique("paa")
    body = {"name": f"PAA {key}", "slug": key, "sku": f"sku-{key}", "gtin": f"gtin-{key}", "price": 5.0,
            "isAllowedToOrder": True, "isPublished": True, "isFeatured": False, "isVisibleIndividually": True,
            "stockTrackingEnabled": False, "length": 1.0, "width": 1.0, "height": 1.0, "categoryIds": [],
            "productImageIds": [], "relatedProductIds": [], "variations": [], "productOptionValues": [],
            "productOptionValueDisplays": []}
    r = admin.post(P, json=body)
    assert r.status_code == 201
    return r.json()["id"], body


def create_value(admin, product_id, attribute_id, value):
    r = admin.post(VAL, json={"productId": product_id, "productAttributeId": attribute_id, "value": value})
    assert r.status_code == 201
    return r.json()


def check_paging(page, content_key, page_size):
    assert page["pageNo"] == 0
    assert page["pageSize"] == page_size
    assert len(page[content_key]) == min(page_size, page["totalElements"])
    assert page["totalPages"] == -(-page["totalElements"] // page_size)
    assert page["isLast"] is (page["totalPages"] <= 1)


# ---------------------------------------------------------------- attribute groups

def test_create_and_get_group(admin):
    name = f"PA group {unique()}"
    r = admin.post(GRP, json={"name": name})
    assert r.status_code == 201
    g = r.json()
    assert g["name"] == name
    assert admin.ok(f"{GRP}/{g['id']}") == {"id": g["id"], "name": name}
    assert {"id": g["id"], "name": name} in admin.ok(GRP)


@pytest.mark.parametrize("body", [{"name": ""}, {"name": " "}, {}], ids=["empty", "blank", "missing"])
def test_group_name_is_required(admin, body):
    assert admin.post(GRP, json=body).status_code == 400


def test_group_name_must_be_unique(admin):
    a, b = create_group(admin), create_group(admin)
    assert admin.post(GRP, json={"name": a["name"]}).status_code == 400
    assert admin.put(f"{GRP}/{b['id']}", json={"name": a["name"]}).status_code == 400
    assert admin.ok(f"{GRP}/{b['id']}")["name"] == b["name"]


def test_update_group(admin):
    g = create_group(admin)
    assert admin.put(f"{GRP}/{g['id']}", json={"name": g["name"]}).status_code == 204
    assert admin.put(f"{GRP}/{g['id']}", json={"name": g["name"] + "x"}).status_code == 204
    assert admin.ok(f"{GRP}/{g['id']}")["name"] == g["name"] + "x"
    assert admin.put(f"{GRP}/{g['id']}", json={"name": ""}).status_code == 400


def test_unknown_group_is_404(admin):
    assert admin.get(f"{GRP}/987654321").status_code == 404
    assert admin.put(f"{GRP}/987654321", json={"name": unique()}).status_code == 404


def test_delete_group(admin):
    g = create_group(admin)
    assert admin.delete(f"{GRP}/{g['id']}").status_code == 204
    assert admin.get(f"{GRP}/{g['id']}").status_code == 404


@pytest.mark.quirk
def test_delete_missing_group_is_204(admin):
    assert admin.delete(f"{GRP}/987654321").status_code == 204


def test_group_with_attributes_cannot_be_deleted(admin):
    g = create_group(admin)
    a = create_attribute(admin, g["id"])
    assert admin.delete(f"{GRP}/{g['id']}").status_code == 400
    assert admin.get(f"{GRP}/{g['id']}").status_code == 200
    assert admin.delete(f"{ATTR}/{a['id']}").status_code == 204
    assert admin.delete(f"{GRP}/{g['id']}").status_code == 204


def test_group_paging(admin):
    create_group(admin)
    check_paging(admin.ok(f"{GRP}/paging", params={"pageSize": 2}), "productAttributeGroupContent", 2)
    check_paging(admin.ok(f"{GRP}/paging"), "productAttributeGroupContent", 10)


# ---------------------------------------------------------------- attributes

def test_create_attribute_in_group(admin):
    g = create_group(admin)
    name = f"PA attr {unique()}"
    r = admin.post(ATTR, json={"name": name, "productAttributeGroupId": g["id"]})
    assert r.status_code == 201
    a = r.json()
    assert (a["name"], a["productAttributeGroup"]) == (name, g["name"])
    assert admin.ok(f"{ATTR}/{a['id']}") == {"id": a["id"], "name": name, "productAttributeGroup": g["name"]}
    assert a in admin.ok(ATTR)


def test_create_attribute_without_group(admin):
    a = create_attribute(admin)
    assert a["productAttributeGroup"] is None
    assert admin.ok(f"{ATTR}/{a['id']}")["productAttributeGroup"] is None


def test_attribute_group_rename_is_reflected(admin):
    g = create_group(admin)
    a = create_attribute(admin, g["id"])
    assert admin.put(f"{GRP}/{g['id']}", json={"name": g["name"] + " new"}).status_code == 204
    assert admin.ok(f"{ATTR}/{a['id']}")["productAttributeGroup"] == g["name"] + " new"


@pytest.mark.parametrize("body", [{"name": ""}, {}], ids=["empty", "missing"])
def test_attribute_name_is_required(admin, body):
    assert admin.post(ATTR, json=body).status_code == 400


def test_attribute_name_must_be_unique(admin):
    a, b = create_attribute(admin), create_attribute(admin)
    assert admin.post(ATTR, json={"name": a["name"]}).status_code == 400
    assert admin.put(f"{ATTR}/{b['id']}", json={"name": a["name"]}).status_code == 400
    assert admin.ok(f"{ATTR}/{b['id']}")["name"] == b["name"]


def test_attribute_with_unknown_group_is_rejected(admin):
    name = f"PA attr {unique()}"
    assert admin.post(ATTR, json={"name": name, "productAttributeGroupId": 987654321}).status_code == 400
    assert name not in [a["name"] for a in admin.ok(ATTR)]


def test_update_attribute_name_and_group(admin):
    a = create_attribute(admin)
    g = create_group(admin)
    new = a["name"] + " v2"
    assert admin.put(f"{ATTR}/{a['id']}", json={"name": new, "productAttributeGroupId": g["id"]}).status_code == 204
    assert admin.ok(f"{ATTR}/{a['id']}") == {"id": a["id"], "name": new, "productAttributeGroup": g["name"]}
    assert admin.put(f"{ATTR}/{a['id']}", json={"name": ""}).status_code == 400
    assert admin.put(f"{ATTR}/{a['id']}", json={"name": new, "productAttributeGroupId": 987654321}).status_code == 400


def test_unknown_attribute_is_404(admin):
    assert admin.get(f"{ATTR}/987654321").status_code == 404
    assert admin.put(f"{ATTR}/987654321", json={"name": unique()}).status_code == 404
    assert admin.delete(f"{ATTR}/987654321").status_code == 404


def test_delete_attribute(admin):
    a = create_attribute(admin)
    assert admin.delete(f"{ATTR}/{a['id']}").status_code == 204
    assert admin.get(f"{ATTR}/{a['id']}").status_code == 404
    assert admin.delete(f"{ATTR}/{a['id']}").status_code == 404


def test_attribute_paging(admin):
    create_attribute(admin)
    check_paging(admin.ok(f"{ATTR}/paging", params={"pageSize": 3}), "productAttributeContent", 3)
    check_paging(admin.ok(f"{ATTR}/paging"), "productAttributeContent", 10)


# ---------------------------------------------------------------- attribute values

def test_attribute_values_flow(admin, anonymous):
    g = create_group(admin)
    a1, a2 = create_attribute(admin, g["id"]), create_attribute(admin)
    pid, body = create_product(admin)
    v1 = create_value(admin, pid, a1["id"], "8 GB")
    assert (v1["nameProductAttribute"], v1["value"]) == (a1["name"], "8 GB")
    v2 = create_value(admin, pid, a2["id"], "Plastic")
    rows = admin.ok(f"{VAL}/{pid}")
    assert sorted((r["id"], r["nameProductAttribute"], r["value"]) for r in rows) == sorted(
        [(v1["id"], a1["name"], "8 GB"), (v2["id"], a2["name"], "Plastic")])
    groups = {grp["name"]: grp["productAttributeValues"]
              for grp in anonymous.ok(f"{SF}/product/{body['slug']}")["productAttributeGroups"]}
    assert groups == {g["name"]: [{"name": a1["name"], "value": "8 GB"}],
                      "None group": [{"name": a2["name"], "value": "Plastic"}]}


def test_update_attribute_value(admin, anonymous):
    a = create_attribute(admin)
    pid, body = create_product(admin)
    v = create_value(admin, pid, a["id"], "old")
    assert admin.put(f"{VAL}/{v['id']}", json={"value": "new"}).status_code == 204
    assert [r["value"] for r in admin.ok(f"{VAL}/{pid}")] == ["new"]
    sf = anonymous.ok(f"{SF}/product/{body['slug']}")["productAttributeGroups"]
    assert sf == [{"name": "None group", "productAttributeValues": [{"name": a["name"], "value": "new"}]}]
    assert admin.put(f"{VAL}/987654321", json={"value": "x"}).status_code == 404


def test_delete_attribute_value(admin, anonymous):
    a = create_attribute(admin)
    pid, body = create_product(admin)
    v = create_value(admin, pid, a["id"], "gone")
    assert admin.delete(f"{VAL}/{v['id']}").status_code == 204
    assert admin.ok(f"{VAL}/{pid}") == []
    assert anonymous.ok(f"{SF}/product/{body['slug']}")["productAttributeGroups"] == []
    assert admin.delete(f"{VAL}/{v['id']}").status_code == 404


def test_attribute_in_use_cannot_be_deleted(admin):
    a = create_attribute(admin)
    pid, _ = create_product(admin)
    v = create_value(admin, pid, a["id"], "x")
    assert admin.delete(f"{ATTR}/{a['id']}").status_code == 400
    assert admin.get(f"{ATTR}/{a['id']}").status_code == 200
    assert admin.delete(f"{VAL}/{v['id']}").status_code == 204
    assert admin.delete(f"{ATTR}/{a['id']}").status_code == 204


@pytest.mark.parametrize("case", ["unknown-product", "unknown-attribute", "missing-attribute"])
def test_attribute_value_with_bad_references_is_rejected(admin, case):
    a = create_attribute(admin)
    pid, _ = create_product(admin)
    body = {"productId": pid, "productAttributeId": a["id"], "value": "x"}
    if case == "unknown-product":
        body["productId"] = 987654321
    elif case == "unknown-attribute":
        body["productAttributeId"] = 987654321
    else:
        del body["productAttributeId"]
    assert admin.post(VAL, json=body).status_code == 400
    assert admin.ok(f"{VAL}/{pid}") == []


@pytest.mark.quirk
def test_attribute_values_of_unknown_product_is_400(admin):
    assert admin.get(f"{VAL}/987654321").status_code == 400


# ---------------------------------------------------------------- templates

def attrs_of(template):
    return sorted((t["productAttribute"]["id"], t["productAttribute"]["name"], t["displayOrder"])
                  for t in template["productAttributeTemplates"])


def test_create_and_get_template(admin):
    a1, a2 = create_attribute(admin), create_attribute(admin)
    name = f"PA tpl {unique()}"
    r = admin.post(TPL, json={"name": name, "productAttributeTemplates": [
        {"productAttributeId": a1["id"], "displayOrder": 2}, {"productAttributeId": a2["id"], "displayOrder": 1}]})
    assert r.status_code == 201
    t = r.json()
    expected = sorted([(a1["id"], a1["name"], 2), (a2["id"], a2["name"], 1)])
    assert t["name"] == name and attrs_of(t) == expected
    got = admin.ok(f"{TPL}/{t['id']}")
    assert got["id"] == t["id"] and got["name"] == name and attrs_of(got) == expected
    assert {"id": t["id"], "name": name} in admin.ok(TPL)


def test_create_template_without_attributes(admin):
    name = f"PA tpl {unique()}"
    r = admin.post(TPL, json={"name": name, "productAttributeTemplates": []})
    assert r.status_code == 201
    assert admin.ok(f"{TPL}/{r.json()['id']}")["productAttributeTemplates"] == []


@pytest.mark.parametrize("case", ["empty-name", "duplicate-name", "unknown-attribute", "no-attribute-list"])
def test_create_template_rejects_bad_body(admin, case):
    name = f"PA tpl {unique()}"
    body = {"name": name, "productAttributeTemplates": []}
    if case == "empty-name":
        body["name"] = ""
    elif case == "duplicate-name":
        assert admin.post(TPL, json=dict(body)).status_code == 201
    elif case == "unknown-attribute":
        body["productAttributeTemplates"] = [{"productAttributeId": 987654321, "displayOrder": 1}]
    else:
        del body["productAttributeTemplates"]
    r = admin.post(TPL, json=body)
    if case == "no-attribute-list":
        assert r.status_code >= 400
    else:
        assert r.status_code == 400
    names = [t["name"] for t in admin.ok(TPL)]
    assert names.count(name) == (1 if case == "duplicate-name" else 0)


def test_update_template_replaces_name_and_attributes(admin):
    a1, a2 = create_attribute(admin), create_attribute(admin)
    name = f"PA tpl {unique()}"
    t = admin.post(TPL, json={"name": name, "productAttributeTemplates": [
        {"productAttributeId": a1["id"], "displayOrder": 1}]}).json()
    assert admin.put(f"{TPL}/{t['id']}", json={"name": name + " v2", "productAttributeTemplates": [
        {"productAttributeId": a2["id"], "displayOrder": 7}]}).status_code == 204
    got = admin.ok(f"{TPL}/{t['id']}")
    assert got["name"] == name + " v2"
    assert attrs_of(got) == [(a2["id"], a2["name"], 7)]
    assert admin.put(f"{TPL}/{t['id']}", json={"name": name + " v2", "productAttributeTemplates": []}).status_code == 204
    assert admin.ok(f"{TPL}/{t['id']}")["productAttributeTemplates"] == []


def test_unknown_template_is_404(admin):
    assert admin.get(f"{TPL}/987654321").status_code == 404
    assert admin.put(f"{TPL}/987654321", json={"name": unique(), "productAttributeTemplates": []}).status_code == 404


def test_template_paging(admin):
    admin.post(TPL, json={"name": f"PA tpl {unique()}", "productAttributeTemplates": []})
    check_paging(admin.ok(f"{TPL}/paging", params={"pageSize": 1}), "productTemplateVms", 1)
    check_paging(admin.ok(f"{TPL}/paging"), "productTemplateVms", 10)
