"""The product search index. Index changes become visible asynchronously."""
import pytest

from conftest import failed, ok, poll, rejected, token_word


def search(anon, path="/esProduct/search", **params):
    params.setdefault("pageSize", 50)
    return anon["search"].data(path, **params)


def names(anon, **params):
    return [p["name"] for p in search(anon, **params)["list"]]


def index(anon, product):
    return anon["search"].do(f"/esProduct/create/{product['id']}")


def wait_for(anon, keyword, count):
    poll(lambda: search(anon, keyword=keyword)["total"] == count, what=f"{count} hits for {keyword}")


def test_index_one_product_and_find_it(anon, product):
    doc = index(anon, product)
    assert doc["name"] == product["name"] and doc["brandName"] == product["brandName"]
    wait_for(anon, product["name"], 1)
    assert names(anon, keyword=product["name"]) == [product["name"]]
    assert names(anon, path="/esProduct/search/simple", keyword=product["name"]) == [product["name"]]


def test_filters_and_sorting(anon, admin):
    stem, brand, category = token_word(), admin.new_brand(), admin.new_category()
    for i, (price, sale) in enumerate([(30, 1), (10, 3), (20, 2)]):
        index(anon, admin.new_product(brand=brand, category=category, skus=((price, 5, None),), sale=sale,
                                      name=f"{stem} {i}"))
    wait_for(anon, stem, 3)

    def order(**params):
        return [n[-1] for n in names(anon, keyword=stem, **params)]

    assert order(sort=1) == ["2", "1", "0"]
    assert order(sort=2) == ["1", "2", "0"]
    assert order(sort=3) == ["1", "2", "0"]
    assert order(sort=4) == ["0", "2", "1"]
    assert sorted(order(brandId=brand["id"], productCategoryId=category["id"])) == ["0", "1", "2"]
    assert order(brandId=brand["id"] + 1000000) == []
    page = search(anon, keyword=stem, pageNum=1, pageSize=2)
    assert page["total"] == 3 and page["totalPage"] == 2 and len(page["list"]) == 1
    assert len(names(anon, brandId=brand["id"])) == 3  # filtering without a keyword


def test_delete_from_index(anon, admin):
    stem = token_word()
    products = [admin.new_product(name=f"{stem} {i}") for i in range(3)]
    for p in products:
        index(anon, p)
    wait_for(anon, stem, 3)
    anon["search"].data(f"/esProduct/delete/{products[0]['id']}")
    wait_for(anon, stem, 2)
    anon["search"].do("/esProduct/delete/batch", params={"ids": [p["id"] for p in products[1:]]})
    wait_for(anon, stem, 0)


def test_import_all_indexes_published_products_only(anon, admin):
    shown = admin.new_product()
    hidden = admin.new_product(publishStatus=0)
    assert anon["search"].do("/esProduct/importAll") >= 1
    wait_for(anon, shown["name"], 1)
    assert names(anon, keyword=hidden["name"]) == []


def test_unpublished_product_cannot_be_indexed(anon, admin):
    failed(anon["search"].post(f"/esProduct/create/{admin.new_product(publishStatus=0)['id']}"))


def test_recommend_similar_products(anon, admin):
    stem, brand, category = token_word(), admin.new_brand(), admin.new_category()
    first = admin.new_product(brand=brand, category=category, name=f"{stem} one")
    second = admin.new_product(brand=brand, category=category, name=f"{stem} two")
    index(anon, first)
    index(anon, second)
    wait_for(anon, stem, 2)
    found = [p["name"] for p in anon["search"].data(f"/esProduct/recommend/{first['id']}")["list"]]
    assert found and found[0] == second["name"] and first["name"] not in found


def test_related_facets(anon, admin):
    category = admin.new_attribute_category()
    param = admin.new_attribute(category["id"], 1)
    value = token_word()
    product = admin.new_product(productAttributeCategoryId=category["id"],
                                productAttributeValueList=[{"productAttributeId": param["id"], "value": value}])
    index(anon, product)
    wait_for(anon, product["name"], 1)
    facets = anon["search"].data("/esProduct/search/relate", keyword=product["name"])
    assert facets["brandNames"] == [product["brandName"]]
    assert facets["productCategoryNames"] == [product["productCategoryName"]]
    assert [(a["attrId"], a["attrName"], a["attrValues"]) for a in facets["productAttrs"]] == \
        [(param["id"], param["name"], [value])]


def test_search_unknown_word(anon):
    assert search(anon, keyword=token_word())["total"] == 0
    assert search(anon, path="/esProduct/search/simple", keyword=token_word())["total"] == 0


@pytest.mark.quirk
def test_bad_page_size_is_a_server_error(anon):
    rejected(anon["search"].get("/esProduct/search", pageSize=0))
