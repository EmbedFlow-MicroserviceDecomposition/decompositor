"""Brand, category, attribute, product and SKU management, and the portal's view of them."""
import pytest

from conftest import failed, ok, rejected, token_word


# -- brands -------------------------------------------------------------------------

def test_brand_create_read_update_delete(admin):
    brand = admin.new_brand(brandStory="story")
    assert admin.data(f"/brand/{brand['id']}")["brandStory"] == "story"
    assert any(b["name"] == brand["name"] for b in admin.data("/brand/listAll"))
    name = token_word()
    assert admin.do(f"/brand/update/{brand['id']}", json={"name": name, "logo": "l"}) == 1
    assert admin.data(f"/brand/{brand['id']}")["name"] == name
    admin.data(f"/brand/delete/{brand['id']}")
    assert admin.data(f"/brand/{brand['id']}") is None
    failed(admin.get(f"/brand/delete/{brand['id']}"))


def test_brand_first_letter_defaults_to_the_name(admin):
    brand = admin.new_brand(firstLetter="")
    assert brand["firstLetter"] == brand["name"][0]


@pytest.mark.parametrize("field,value", [("name", ""), ("logo", ""), ("sort", -1), ("showStatus", 5),
                                         ("factoryStatus", 5)])
def test_brand_validation(admin, field, value):
    body = {"name": token_word(), "logo": "l", field: value}
    failed(admin.post("/brand/create", json=body), 404)


def test_brand_batch_operations(admin):
    ids = [admin.new_brand()["id"], admin.new_brand()["id"]]
    assert admin.do("/brand/update/showStatus", params={"ids": ids, "showStatus": 0}) == 2
    assert admin.do("/brand/update/factoryStatus", params={"ids": ids, "factoryStatus": 0}) == 2
    for i in ids:
        row = admin.data(f"/brand/{i}")
        assert row["showStatus"] == 0 and row["factoryStatus"] == 0
    assert admin.do("/brand/delete/batch", params={"ids": ids}) == 2
    assert admin.data(f"/brand/{ids[0]}") is None


def test_brand_paging_and_sort(admin):
    stem = token_word()
    for i in range(3):
        admin.new_brand(name=f"{stem}{i}", sort=i)
    page = admin.data("/brand/list", keyword=stem, pageSize=2, pageNum=1)
    assert page["total"] == 3 and page["totalPage"] == 2
    assert [b["name"] for b in page["list"]] == [f"{stem}2", f"{stem}1"]
    assert len(admin.data("/brand/list", keyword=stem, pageSize=2, pageNum=2)["list"]) == 1


def test_renaming_a_brand_renames_it_on_products(admin):
    brand = admin.new_brand()
    product = admin.new_product(brand=brand)
    name = token_word()
    admin.do(f"/brand/update/{brand['id']}", json={"name": name, "logo": "l"})
    assert admin.data("/product/list", keyword=product["name"])["list"][0]["brandName"] == name


def test_portal_brand_detail_and_products(anon, admin):
    brand = admin.new_brand()
    product = admin.new_product(brand=brand)
    assert anon["portal"].data(f"/brand/detail/{brand['id']}")["name"] == brand["name"]
    page = anon["portal"].data("/brand/productList", brandId=brand["id"])
    assert [p["name"] for p in page["list"]] == [product["name"]]


@pytest.mark.quirk
def test_portal_brand_product_list_requires_brand(anon):
    rejected(anon["portal"].get("/brand/productList"))


# -- categories ---------------------------------------------------------------------

def test_category_tree(anon, admin):
    parent = admin.new_category()
    child = admin.new_category(parent=parent["id"])
    assert parent["level"] == 0 and child["level"] == 1
    assert admin.data(f"/productCategory/{child['id']}")["parentId"] == parent["id"]

    node = next(c for c in admin.data("/productCategory/list/withChildren") if c["id"] == parent["id"])
    assert [c["name"] for c in node["children"]] == [child["name"]]
    tree = anon["portal"].data("/product/categoryTreeList")
    node = next(c for c in tree if c["id"] == parent["id"])
    assert [c["name"] for c in node["children"]] == [child["name"]]
    listed = anon["portal"].data(f"/home/productCateList/{parent['id']}")
    assert [c["name"] for c in listed] == [child["name"]]


def test_category_update_status_and_delete(anon, admin):
    parent = admin.new_category()
    child = admin.new_category(parent=parent["id"])
    product = admin.new_product(category=child)
    name = token_word()
    body = {"parentId": parent["id"], "name": name, "navStatus": 0, "showStatus": 1, "sort": 3}
    assert admin.do(f"/productCategory/update/{child['id']}", json=body) == 1
    assert admin.data(f"/productCategory/{child['id']}")["name"] == name
    assert admin.data("/product/list", keyword=product["name"])["list"][0]["productCategoryName"] == name

    ids = [child["id"]]
    assert admin.do("/productCategory/update/navStatus", params={"ids": ids, "navStatus": 1}) == 1
    assert admin.do("/productCategory/update/showStatus", params={"ids": ids, "showStatus": 0}) == 1
    row = admin.data(f"/productCategory/{child['id']}")
    assert row["navStatus"] == 1 and row["showStatus"] == 0
    assert anon["portal"].data(f"/home/productCateList/{parent['id']}") == []

    assert admin.do(f"/productCategory/delete/{child['id']}") == 1
    assert admin.data(f"/productCategory/{child['id']}") is None


@pytest.mark.parametrize("field,value", [("name", ""), ("sort", -1), ("showStatus", 2), ("navStatus", 2)])
def test_category_validation(admin, field, value):
    body = {"parentId": 0, "name": token_word(), "navStatus": 0, "showStatus": 1, "sort": 0, field: value}
    failed(admin.post("/productCategory/create", json=body), 404)


# -- attributes ---------------------------------------------------------------------

def counts(admin, category_id):
    row = admin.data(f"/productAttribute/category/{category_id}")
    return row["attributeCount"], row["paramCount"]


def test_attribute_category_and_attributes(admin):
    cid = admin.new_attribute_category()["id"]
    spec = admin.new_attribute(cid, 0)
    param = admin.new_attribute(cid, 1)
    assert counts(admin, cid) == (1, 1)
    assert admin.data(f"/productAttribute/{spec['id']}")["name"] == spec["name"]
    assert [a["name"] for a in admin.data(f"/productAttribute/list/{cid}", type=1)["list"]] == [param["name"]]

    with_attr = next(c for c in admin.data("/productAttribute/category/list/withAttr") if c["id"] == cid)
    assert [a["name"] for a in with_attr["productAttributeList"]] == [param["name"]]  # parameters only

    name = token_word()
    assert admin.do(f"/productAttribute/update/{spec['id']}", json=dict(spec, name=name)) == 1
    assert admin.data(f"/productAttribute/{spec['id']}")["name"] == name

    linked = admin.new_category(attributes=[spec["id"]])
    info = admin.data(f"/productAttribute/attrInfo/{linked['id']}")
    assert info == [{"attributeId": spec["id"], "attributeCategoryId": cid}]

    assert admin.do("/productAttribute/delete", params={"ids": [spec["id"]]}) == 1
    assert admin.do("/productAttribute/delete", params={"ids": [param["id"]]}) == 1
    assert counts(admin, cid) == (0, 0)

    renamed = token_word()
    assert admin.do(f"/productAttribute/category/update/{cid}", params={"name": renamed}) == 1
    assert admin.data(f"/productAttribute/category/{cid}")["name"] == renamed
    assert admin.data(f"/productAttribute/category/delete/{cid}") == 1
    assert admin.data(f"/productAttribute/category/{cid}") is None


@pytest.mark.quirk
def test_attribute_list_requires_type(admin):
    rejected(admin.get("/productAttribute/list/1"))


# -- products and SKUs ----------------------------------------------------------------

def test_product_create_and_edit_info(admin):
    brand, category = admin.new_brand(), admin.new_category()
    product = admin.new_product(brand=brand, category=category, skus=((100, 5, None), (200, 7, None)))
    info = admin.data(f"/product/updateInfo/{product['id']}")
    assert info["name"] == product["name"] and info["brandId"] == brand["id"]
    assert sorted(s["stock"] for s in info["skuStockList"]) == [5, 7]


def test_product_update_replaces_skus(admin):
    product = admin.new_product(skus=((100, 5, None), (200, 7, None)))
    info = admin.data(f"/product/updateInfo/{product['id']}")
    name = token_word()
    kept = info["skuStockList"][0]
    kept["stock"] = 42
    info.update(name=name, skuStockList=[kept])
    assert admin.do(f"/product/update/{product['id']}", json=info) == 1
    assert admin.data("/product/list", keyword=name)["list"][0]["id"] == product["id"]
    assert [(s["id"], s["stock"]) for s in admin.skus(product["id"])] == [(kept["id"], 42)]


def test_product_list_filters(admin):
    brand, category = admin.new_brand(), admin.new_category()
    product = admin.new_product(brand=brand, category=category)
    for params in ({"keyword": product["name"]}, {"productSn": product["productSn"]},
                   {"brandId": brand["id"]}, {"productCategoryId": category["id"]},
                   {"brandId": brand["id"], "publishStatus": 1, "verifyStatus": 0}):
        assert [p["name"] for p in admin.data("/product/list", **params)["list"]] == [product["name"]], params
    assert admin.data("/product/list", brandId=brand["id"], publishStatus=0)["total"] == 0
    for keyword in (product["name"], product["productSn"]):
        assert [p["name"] for p in admin.data("/product/simpleList", keyword=keyword)] == [product["name"]]


def test_product_status_switches(admin, product):
    ids = [product["id"]]
    assert admin.do("/product/update/publishStatus", params={"ids": ids, "publishStatus": 0}) == 1
    assert admin.do("/product/update/newStatus", params={"ids": ids, "newStatus": 1}) == 1
    assert admin.do("/product/update/recommendStatus", params={"ids": ids, "recommendStatus": 1}) == 1
    assert admin.do("/product/update/verifyStatus", params={"ids": ids, "verifyStatus": 1, "detail": "ok"}) == 1
    row = admin.data("/product/list", keyword=product["name"])["list"][0]
    assert (row["publishStatus"], row["newStatus"], row["recommandStatus"], row["verifyStatus"]) == (0, 1, 1, 1)
    assert admin.do("/product/update/deleteStatus", params={"ids": ids, "deleteStatus": 1}) == 1
    assert admin.data("/product/list", keyword=product["name"])["total"] == 0
    assert admin.data("/product/simpleList", keyword=product["name"]) == []


def test_sku_search_and_update(admin):
    product = admin.new_product(skus=((100, 5, None), (200, 7, None)))
    first = product["skus"][0]
    found = admin.data(f"/sku/{product['id']}", keyword=first["skuCode"])
    assert [s["id"] for s in found] == [first["id"]]
    skus = admin.skus(product["id"])
    for s in skus:
        s["stock"] = 99
    assert admin.do(f"/sku/update/{product['id']}", json=skus) >= 2  # counts database row changes
    assert [s["stock"] for s in admin.skus(product["id"])] == [99, 99]


@pytest.mark.quirk
def test_sku_update_drops_promotion_price_and_stock_lock(member, admin):
    product = admin.new_product(skus=((100, 5, 80),))
    assert admin.sku(product)["promotionPrice"] == 80
    member.place_order(product, quantity=2)
    assert admin.sku(product)["lockStock"] == 2
    admin.do(f"/sku/update/{product['id']}", json=admin.skus(product["id"]))
    after = admin.sku(product)
    assert after.get("promotionPrice") is None and not after.get("lockStock")


def test_portal_product_detail(anon, admin):
    category = admin.new_attribute_category()
    spec = admin.new_attribute(category["id"], 0)
    product = admin.new_product(productAttributeCategoryId=category["id"],
                                productAttributeValueList=[{"productAttributeId": spec["id"], "value": "red"}])
    detail = anon["portal"].data(f"/product/detail/{product['id']}")
    assert detail["product"]["name"] == product["name"]
    assert detail["brand"]["name"] == product["brandName"]
    assert [a["name"] for a in detail["productAttributeList"]] == [spec["name"]]
    assert [v["value"] for v in detail["productAttributeValueList"]] == ["red"]
    assert len(detail["skuStockList"]) == 1


def test_portal_product_detail_shows_promotions(anon, admin):
    ladder = admin.new_product(promotionType=3, productLadderList=[{"count": 2, "discount": 0.8, "price": 0}])
    reduction = admin.new_product(promotionType=4,
                                  productFullReductionList=[{"fullPrice": 100, "reducePrice": 10}])
    assert anon["portal"].data(f"/product/detail/{ladder['id']}")["productLadderList"][0]["count"] == 2
    detail = anon["portal"].data(f"/product/detail/{reduction['id']}")
    assert detail["productFullReductionList"][0]["reducePrice"] == 10


@pytest.mark.quirk
def test_portal_detail_of_missing_product_is_a_server_error(anon):
    rejected(anon["portal"].get("/product/detail/999999999"))


def test_portal_search_filters_and_sorts(anon, admin):
    brand, category, stem = admin.new_brand(), admin.new_category(), token_word()
    for i, (price, sale) in enumerate([(30, 1), (10, 3), (20, 2)]):
        admin.new_product(brand=brand, category=category, name=f"{stem}{i}", skus=((price, 5, None),), sale=sale)

    def names(**params):
        params.setdefault("pageNum", 1)
        return [p["name"][-1] for p in anon["portal"].data("/product/search", keyword=stem, **params)["list"]]

    assert names(sort=1) == ["2", "1", "0"]
    assert names(sort=2) == ["1", "2", "0"]
    assert names(sort=3) == ["1", "2", "0"]
    assert names(sort=4) == ["0", "2", "1"]
    assert sorted(names(brandId=brand["id"], productCategoryId=category["id"])) == ["0", "1", "2"]
    assert names(brandId=brand["id"] + 1000000) == []
    page = anon["portal"].data("/product/search", keyword=stem, pageNum=1, pageSize=2)
    assert page["total"] == 3 and len(page["list"]) == 2


@pytest.mark.quirk
def test_portal_search_default_page_is_empty(anon, admin):
    product = admin.new_product()
    found = anon["portal"].data("/product/search", keyword=product["name"])  # pageNum defaults to 0
    assert found["total"] == 1 and found["list"] == []


@pytest.mark.quirk
def test_portal_search_shows_unpublished_products(anon, admin):
    product = admin.new_product(publishStatus=0)
    found = anon["portal"].data("/product/search", keyword=product["name"], pageNum=1)
    assert [p["name"] for p in found["list"]] == [product["name"]]
