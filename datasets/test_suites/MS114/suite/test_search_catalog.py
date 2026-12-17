"""Storefront catalogue search and suggestions over the sample catalogue."""
import math

import pytest

from async_support import SEARCH, SUGGEST, ids, search, suggestions

IPHONES = {"iphone-15": 799.0, "iphone-15-plus": 859.0, "iphone-15-pro": 899.0, "iphone-15-pro-max": 1199.0}


def slugs(result):
    return [p["slug"] for p in result["products"]]


def test_keyword_search_finds_sample_product_with_listing_fields(anonymous):
    result = search(anonymous, keyword="iphone", size=50)
    assert result["pageNo"] == 0 and result["pageSize"] == 50
    found = {p["slug"]: p for p in result["products"]}
    assert set(IPHONES) <= set(found)
    p = found["iphone-15"]
    assert p["name"] == "iPhone 15"
    assert p["price"] == 799.0
    assert p["isPublished"] is True and p["isAllowedToOrder"] is True
    assert p["isFeatured"] is True and p["isVisibleIndividually"] is True
    assert isinstance(p["id"], int) and "thumbnailId" in p and "createdOn" in p


def test_default_paging_is_first_page_of_twelve(anonymous):
    result = search(anonymous, keyword="iphone")
    assert result["pageNo"] == 0
    assert result["pageSize"] == 12
    assert result["totalPages"] == math.ceil(result["totalElements"] / 12)
    assert len(result["products"]) == min(12, result["totalElements"])


def test_response_contains_brand_category_attribute_facets(anonymous):
    result = search(anonymous, keyword="iphone")
    aggs = result["aggregations"]
    assert set(aggs) == {"brands", "categories", "attributes"}
    assert aggs["brands"].get("apple", 0) >= 4
    assert aggs["categories"].get("iPhone", 0) >= 1
    assert all(isinstance(v, int) for facet in aggs.values() for v in facet.values())


def test_empty_keyword_matches_nothing(anonymous):
    result = search(anonymous)
    assert result["products"] == []
    assert result["totalElements"] == 0 and result["totalPages"] == 0
    assert result["isLast"] is True
    assert result["aggregations"] == {"brands": {}, "categories": {}, "attributes": {}}


def test_keyword_is_fuzzy_by_one_edit(anonymous):
    assert "iphone-15" in slugs(search(anonymous, keyword="iphne", size=50))


def test_keyword_is_case_insensitive(anonymous):
    assert "iphone-15" in slugs(search(anonymous, keyword="IPHONE", size=50))


def test_brand_filter_is_case_insensitive_and_excludes_other_brands(anonymous):
    apple = slugs(search(anonymous, keyword="iphone", brand="Apple", size=50))
    assert set(IPHONES) <= set(apple)
    samsung = slugs(search(anonymous, keyword="iphone", brand="samsung", size=50))
    assert not set(IPHONES) & set(samsung)


def test_category_filter(anonymous):
    in_category = slugs(search(anonymous, keyword="iphone", category="iPhone", size=50))
    assert in_category and set(in_category) <= set(slugs(search(anonymous, keyword="iphone", size=50)))
    assert not set(IPHONES) & set(slugs(search(anonymous, keyword="iphone", category="Laptop", size=50)))


def test_price_range_is_inclusive(anonymous):
    result = search(anonymous, keyword="iphone", brand="apple", minPrice=859, maxPrice=899, size=50)
    found = set(slugs(result))
    assert {"iphone-15-plus", "iphone-15-pro"} <= found
    assert not {"iphone-15", "iphone-15-pro-max"} & found
    assert all(859 <= p["price"] <= 899 for p in result["products"])


def test_min_price_only(anonymous):
    result = search(anonymous, keyword="iphone", brand="apple", minPrice=1000, size=50)
    assert "iphone-15-pro-max" in slugs(result)
    assert all(p["price"] >= 1000 for p in result["products"])


def test_filters_do_not_narrow_the_facets(anonymous):
    unfiltered = search(anonymous, keyword="iphone")["aggregations"]
    filtered = search(anonymous, keyword="iphone", brand="samsung", maxPrice=1)
    assert filtered["products"] == []
    assert filtered["aggregations"] == unfiltered


@pytest.mark.parametrize("sort,reverse", [("PRICE_ASC", False), ("PRICE_DESC", True)])
def test_sort_by_price(anonymous, sort, reverse):
    result = search(anonymous, keyword="iphone", brand="apple", sortType=sort, size=50)
    prices = [p["price"] for p in result["products"]]
    assert len(prices) >= 4
    assert prices == sorted(prices, reverse=reverse)


def test_paging_through_results(anonymous):
    total = search(anonymous, keyword="iphone", brand="apple", size=50)["totalElements"]
    first = search(anonymous, keyword="iphone", brand="apple", size=2, page=0, sortType="PRICE_ASC")
    assert first["pageSize"] == 2 and len(first["products"]) == 2
    assert first["totalElements"] == total and first["totalPages"] == math.ceil(total / 2)
    assert first["isLast"] is False
    last = search(anonymous, keyword="iphone", brand="apple", size=2, page=first["totalPages"] - 1,
                  sortType="PRICE_ASC")
    assert last["isLast"] is True and last["pageNo"] == first["totalPages"] - 1
    assert not set(ids(first)) & set(ids(last))


def test_page_beyond_the_end_is_empty(anonymous):
    result = search(anonymous, keyword="iphone", page=500)
    assert result["products"] == []
    assert result["pageNo"] == 500
    assert result["totalElements"] > 0


@pytest.mark.quirk
def test_unknown_sort_type_is_a_server_error(anonymous):
    assert anonymous.get(SEARCH, params={"keyword": "iphone", "sortType": "NAME"}).status_code == 500


@pytest.mark.quirk
def test_negative_page_is_a_server_error(anonymous):
    assert anonymous.get(SEARCH, params={"keyword": "iphone", "page": -1}).status_code == 500


def test_suggest_by_name_prefix(anonymous):
    names = suggestions(anonymous, "iph")
    assert {"iPhone 15", "iPhone 15 Pro", "iPhone 15 Plus", "iPhone 15 Pro Max"} <= set(names)


def test_suggest_matches_phrase_prefix(anonymous):
    names = suggestions(anonymous, "iphone 15 pro m")
    assert "iPhone 15 Pro Max" in names
    assert "iPhone 15 Plus" not in names


def test_suggest_without_match_is_empty(anonymous):
    assert suggestions(anonymous, "qqzzxxv") == []


def test_suggest_empty_keyword_is_empty(anonymous):
    assert suggestions(anonymous, "") == []


def test_suggest_requires_keyword(anonymous):
    assert anonymous.get(SUGGEST).status_code == 400
