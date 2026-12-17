"""The search index follows product changes made through the backoffice (asynchronously)."""
import pytest

from async_support import (create_brand, create_category, create_product, fresh_admin, ids, quiet_search,
                           search, settle_search, suggestions, update_product)
from conftest import Client, quietly, settle, unique


@pytest.fixture(scope="module")
def catalog(http):
    """Three published products sharing a unique word, one brand and one category."""
    admin = fresh_admin(http)
    word = unique("zw").replace("-", "")
    brand = create_brand(admin)
    category = create_category(admin)
    products = [create_product(admin, f"Gadget {word} {n}", price=price, brand_id=brand["id"],
                               category_ids=[category["id"]])
                for n, price in (("one", 10.0), ("two", 20.0), ("three", 30.0))]
    want = {p["id"] for p in products}
    result = settle_search(Client(http), word, lambda r: want <= set(ids(r)))
    assert want <= set(ids(result)), "products did not reach the search index"
    return {"word": word, "brand": brand, "category": category, "products": products}


def test_new_product_is_searchable_with_its_fields(anonymous, catalog):
    result = search(anonymous, keyword=catalog["word"])
    assert result["totalElements"] == 3
    one = next(p for p in result["products"] if p["id"] == catalog["products"][0]["id"])
    assert one["name"] == f"Gadget {catalog['word']} one"
    assert one["slug"] == catalog["products"][0]["slug"]
    assert one["price"] == 10.0
    assert one["isPublished"] is True and one["isAllowedToOrder"] is True
    assert one["isFeatured"] is False and one["isVisibleIndividually"] is True
    assert one["thumbnailId"] is None


def test_facets_count_new_products(anonymous, catalog):
    aggs = search(anonymous, keyword=catalog["word"])["aggregations"]
    assert aggs["brands"] == {catalog["brand"]["name"].lower(): 3}
    assert aggs["categories"] == {catalog["category"]["name"]: 3}
    assert aggs["attributes"] == {}


def test_brand_and_category_filters_on_new_products(anonymous, catalog):
    want = {p["id"] for p in catalog["products"]}
    assert set(ids(search(anonymous, keyword=catalog["word"], brand=catalog["brand"]["name"]))) == want
    assert set(ids(search(anonymous, keyword=catalog["word"], category=catalog["category"]["name"]))) == want
    assert ids(search(anonymous, keyword=catalog["word"], brand="apple")) == []


def test_multiple_filter_values_are_alternatives(anonymous, catalog):
    both = search(anonymous, keyword=catalog["word"], brand=f"apple,{catalog['brand']['name']}")
    assert len(both["products"]) == 3


def test_keyword_matches_brand_name(anonymous, catalog):
    want = {p["id"] for p in catalog["products"]}
    assert want <= set(ids(search(anonymous, keyword=catalog["brand"]["name"], size=50)))


def test_keyword_matches_category_name(anonymous, catalog):
    want = {p["id"] for p in catalog["products"]}
    assert want <= set(ids(search(anonymous, keyword=catalog["category"]["name"], size=50)))


def test_price_range_on_new_products(anonymous, catalog):
    result = search(anonymous, keyword=catalog["word"], minPrice=15, maxPrice=25)
    assert ids(result) == [catalog["products"][1]["id"]]
    assert ids(search(anonymous, keyword=catalog["word"], minPrice=10, maxPrice=10)) == [catalog["products"][0]["id"]]


def test_price_sort_on_new_products(anonymous, catalog):
    asc = search(anonymous, keyword=catalog["word"], sortType="PRICE_ASC")
    assert [p["price"] for p in asc["products"]] == [10.0, 20.0, 30.0]
    desc = search(anonymous, keyword=catalog["word"], sortType="PRICE_DESC")
    assert [p["price"] for p in desc["products"]] == [30.0, 20.0, 10.0]


def test_paging_on_new_products(anonymous, catalog):
    first = search(anonymous, keyword=catalog["word"], size=2, page=0, sortType="PRICE_ASC")
    second = search(anonymous, keyword=catalog["word"], size=2, page=1, sortType="PRICE_ASC")
    assert [p["price"] for p in first["products"]] == [10.0, 20.0]
    assert [p["price"] for p in second["products"]] == [30.0]
    assert (first["totalElements"], first["totalPages"], first["isLast"]) == (3, 2, False)
    assert (second["pageNo"], second["isLast"]) == (1, True)


def test_suggest_finds_new_product(anonymous, catalog):
    names = suggestions(anonymous, f"gadget {catalog['word']} t")
    assert sorted(names) == sorted([f"Gadget {catalog['word']} two", f"Gadget {catalog['word']} three"])


def test_unpublished_product_is_not_searchable(admin, anonymous):
    word = unique("zh").replace("-", "")
    create_product(admin, f"Hidden {word}", published=False)
    result = quietly(lambda: search(anonymous, keyword=word))
    assert result["products"] == [] and result["totalElements"] == 0


@pytest.mark.quirk
def test_unpublished_product_still_appears_in_suggestions(admin, anonymous):
    word = unique("zh").replace("-", "")
    create_product(admin, f"Hidden {word}", published=False)
    names = settle(lambda: suggestions(anonymous, f"hidden {word}"), lambda n: n)
    assert names == [f"Hidden {word}"]


def test_update_propagates_name_and_price(admin, anonymous):
    word = unique("zu").replace("-", "")
    product = create_product(admin, f"Before {word}", price=5.0)
    settle_search(anonymous, word, lambda r: ids(r) == [product["id"]])
    update_product(admin, product, name=f"After {word}", price=7.5)
    result = settle_search(anonymous, word, lambda r: r["products"] and r["products"][0]["name"] == f"After {word}")
    assert [(p["id"], p["name"], p["price"]) for p in result["products"]] == [(product["id"], f"After {word}", 7.5)]
    assert ids(search(anonymous, keyword=word, maxPrice=6)) == []
    assert suggestions(anonymous, f"after {word}") == [f"After {word}"]


def test_publishing_a_hidden_product_makes_it_searchable(admin, anonymous):
    word = unique("zh").replace("-", "")
    product = create_product(admin, f"Later {word}", published=False)
    update_product(admin, product, isPublished=True)
    result = settle_search(anonymous, word, lambda r: ids(r) == [product["id"]])
    assert ids(result) == [product["id"]]


def test_unpublishing_removes_product_from_search(admin, anonymous):
    word = unique("zr").replace("-", "")
    product = create_product(admin, f"Gone {word}")
    settle_search(anonymous, word, lambda r: ids(r) == [product["id"]])
    update_product(admin, product, isPublished=False)
    result = settle_search(anonymous, word, lambda r: r["products"] == [])
    assert result["products"] == []
    assert settle(lambda: suggestions(anonymous, f"gone {word}"), lambda n: n == []) == []


def test_deleting_removes_product_from_search(admin, anonymous):
    word = unique("zd").replace("-", "")
    product = create_product(admin, f"Deleted {word}")
    settle_search(anonymous, word, lambda r: ids(r) == [product["id"]])
    assert admin.delete(f"/product/backoffice/products/{product['id']}").status_code == 204
    result = settle_search(anonymous, word, lambda r: r["products"] == [])
    assert result["products"] == [] and result["totalElements"] == 0


@pytest.mark.quirk
def test_republished_product_does_not_return_to_search(admin, anonymous):
    word = unique("zq").replace("-", "")
    product = create_product(admin, f"Again {word}")
    settle_search(anonymous, word, lambda r: ids(r) == [product["id"]])
    assert admin.delete(f"/product/backoffice/products/{product['id']}").status_code == 204
    settle_search(anonymous, word, lambda r: r["products"] == [])
    update_product(admin, product, isPublished=True)
    assert quiet_search(anonymous, word)["products"] == []
