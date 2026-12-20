import time

import pytest

from conftest import BLOG, BLOG_CMD, rid, unique, wait_for

FUTURE = "2500-01-01T00:00:00+00:00"
KEYS = {"aggregateVersion", "title", "rawContent", "renderContent", "publicSlug", "draft", "broadcast",
        "publishAt", "category", "authorId", "_links"}


@pytest.mark.parametrize("category", ["ENGINEERING", "RELEASES", "NEWS_AND_EVENTS"])
def test_create_and_read(api, category):
    body, post = api.new_blog(category=category, broadcast=True)
    assert set(post) == KEYS
    for key in ("title", "rawContent", "publicSlug", "draft", "broadcast", "category"):
        assert post[key] == body[key]
    assert post["renderContent"] == body["rawContent"]
    assert post["publishAt"] == body["publishAt"].replace("+00:00", ".000+0000")
    assert (post["authorId"], post["aggregateVersion"]) == ("anonymousUser", 0)
    assert set(post["_links"]) == {"self", "blogPost"}
    r = api.get(f"{BLOG}/{rid(post)}")
    assert r.status_code == 200
    assert r.headers["content-type"] == "application/hal+json;charset=UTF-8"
    assert r.json() == post
    assert post["_links"]["self"]["href"].endswith(f"{BLOG}/{rid(post)}")


def test_create_response_is_empty(api):
    r = api.post(BLOG_CMD, json=api.blog_body())
    assert (r.status_code, r.content) == (201, b"")


@pytest.mark.parametrize("field,message", [("title", "Title is mandatory"), ("rawContent", "mandatory"),
                                           ("publicSlug", "PublicSlug is mandatory")])
def test_missing_field(api, field, message):
    body = api.blog_body()
    del body[field]
    r = api.post(BLOG_CMD, json=body)
    assert r.status_code == 400
    assert r.headers["content-type"].startswith("text/plain")
    assert message in r.text and f"propertyPath={field}" in r.text


def test_publish_date_must_be_future(api):
    body = api.blog_body(publishAt="2001-01-01T00:00:00+00:00")
    r = api.post(BLOG_CMD, json=body)
    assert r.status_code == 400
    assert "Publish at date must be the future" in r.text
    assert api.find_blog(body["title"]) is None


def test_unknown_category(api):
    r = api.post(BLOG_CMD, json=api.blog_body(category="X"))
    assert (r.status_code, r.text) == (400, "HttpMessageNotReadableException")


def test_wrong_content_type(api):
    assert api.post(BLOG_CMD, content=b"x", headers={"Content-Type": "text/plain"}).status_code == 415


def test_command_is_post_only(api):
    assert api.get(BLOG_CMD).status_code == 405


def test_publish(api):
    body, post = api.new_blog()
    r = api.post(f"{BLOG_CMD}/{rid(post)}/publishcommand", json={"publishAt": FUTURE})
    assert (r.status_code, r.content) == (202, b"")
    updated = wait_for(lambda: (p := api.find_blog(body["title"])) and not p["draft"] and p, "publish")
    assert updated["publishAt"] == "2500-01-01T00:00:00.000+0000"
    assert updated["aggregateVersion"] == 1
    assert updated["title"] == body["title"]


def test_publish_twice(api):
    body, post = api.new_blog()
    url = f"{BLOG_CMD}/{rid(post)}/publishcommand"
    assert api.post(url, json={"publishAt": FUTURE}).status_code == 202
    r = api.post(url, json={"publishAt": FUTURE})
    assert (r.status_code, r.text) == (500, "Internal Error")


def test_publish_unknown(api):
    r = api.post(f"{BLOG_CMD}/nope/publishcommand", json={"publishAt": FUTURE})
    assert r.status_code == 500
    body = r.json()
    assert body["exception"] == "org.axonframework.commandhandling.model.AggregateNotFoundException"
    assert body["message"] == "The aggregate was not found in the event store"
    assert body["path"] == "/blogpostcommands/nope/publishcommand"


def test_read_unknown(api):
    assert api.get(f"{BLOG}/nope").status_code == 404
    assert api.get(f"{BLOG}/search/findByTitle", params={"title": unique()}).status_code == 404


def test_read_side_not_writable(api):
    _, post = api.new_blog()
    assert api.request("DELETE", f"{BLOG}/{rid(post)}").status_code == 405


def test_search_index(api):
    links = api.get(f"{BLOG}/search").json()["_links"]
    assert {"findByTitle", "findByDraftTrue", "findByCategoryAndDraftFalse", "findByDateYear",
            "findByDateYearMonth", "findByDateYearMonthDay", "findByDraftFalseAndPublishAtAfter",
            "findByPublicSlugAndDraftFalseAndPublishAtBefore"} <= set(links)


def test_search_by_date(api):
    body, _ = api.new_blog()
    year = body["publishAt"][:4]
    for name, params in [("findByDateYear", {"year": year}), ("findByDateYearMonth", {"year": year, "month": 3}),
                         ("findByDateYearMonthDay", {"year": year, "month": 3, "day": 4})]:
        r = api.get(f"{BLOG}/search/{name}", params={**params, "size": 500})
        assert r.status_code == 200
        assert body["title"] in [p["title"] for p in r.json()["_embedded"]["blogposts"]]


def test_drafts_search(api):
    body, _ = api.new_blog()
    first = api.get(f"{BLOG}/search/findByDraftTrue", params={"size": 2000}).json()
    assert body["title"] in [p["title"] for p in first["_embedded"]["blogposts"]]
    assert all(p["draft"] for p in first["_embedded"]["blogposts"])


def test_paging(api):
    api.new_blog()
    api.new_blog()
    page = api.get(BLOG, params={"size": 1, "sort": "title"}).json()
    assert len(page["_embedded"]["blogposts"]) == 1
    assert page["page"]["size"] == 1 and page["page"]["totalElements"] >= 2
    assert page["page"]["totalPages"] == page["page"]["totalElements"]
    assert {"first", "self", "next", "last", "profile"} <= set(page["_links"])
