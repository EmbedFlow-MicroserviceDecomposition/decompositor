"""Home page management (adverts, recommendations), flash sales, and the public home page."""
import time

import pytest

from conftest import ALL, token_word


def home(anon, path="/home/content", **params):
    return anon["portal"].data(path, **params)


def top_sort():
    """Higher than anything an earlier run used, so new rows lead the home page."""
    return int(time.time())


def test_home_content_shape(anon):
    content = home(anon)
    for key in ("advertiseList", "brandList", "homeFlashPromotion", "newProductList", "hotProductList",
                "subjectList"):
        assert key in content


def test_advertise_crud_and_home(anon, admin):
    name = token_word()
    body = {"name": name, "type": 1, "pic": "p", "startTime": "2020-01-01T00:00:00+08:00",
            "endTime": "2090-03-04T12:00:00+08:00", "status": 1, "url": "u", "note": "n", "sort": 0}
    assert admin.do("/home/advertise/create", json=body) == 1
    row = admin.find("/home/advertise/list", "name", name, name=name)
    assert (row["clickCount"], row["orderCount"]) == (0, 0)
    assert admin.data("/home/advertise/list", name=name, type=1, endTime="2090-03-04")["total"] == 1
    assert admin.data("/home/advertise/list", name=name, type=0)["total"] == 0
    assert name in [a["name"] for a in home(anon)["advertiseList"]]

    assert admin.do(f"/home/advertise/update/status/{row['id']}", params={"status": 0}) == 1
    assert name not in [a["name"] for a in home(anon)["advertiseList"]]
    assert admin.do(f"/home/advertise/update/{row['id']}", json=dict(row, status=0, note="changed")) == 1
    assert admin.data(f"/home/advertise/{row['id']}")["note"] == "changed"
    assert admin.do("/home/advertise/delete", params={"ids": [row["id"]]}) == 1
    assert admin.data(f"/home/advertise/{row['id']}") is None


def exercise_recommendation(admin, kind, body, name_key, visible):
    """Create, sort, toggle and delete one home-page recommendation row."""
    base = f"/home/{kind}"
    name = body[name_key]
    assert admin.do(f"{base}/create", json=[body]) == 1
    row = admin.find(f"{base}/list", name_key, name, **{name_key: name})
    assert row["recommendStatus"] == 1
    try:
        assert admin.do(f"{base}/update/sort/{row['id']}", params={"sort": top_sort()}) == 1
        assert visible is None or name in visible()
        assert admin.do(f"{base}/update/recommendStatus",
                        params={"ids": [row["id"]], "recommendStatus": 0}) == 1
        assert visible is None or name not in visible()
        assert admin.data(f"{base}/list", recommendStatus=0, **{name_key: name})["total"] == 1
        assert admin.data(f"{base}/list", recommendStatus=1, **{name_key: name})["total"] == 0
    finally:
        assert admin.do(f"{base}/delete", params={"ids": [row["id"]]}) == 1
    assert admin.data(f"{base}/list", **{name_key: name})["total"] == 0


def test_home_recommended_brand(anon, admin):
    brand = admin.new_brand()

    def visible():
        listed = [b["name"] for b in anon["portal"].data("/brand/recommendList", pageSize=6)]
        assert [b["name"] for b in home(anon)["brandList"]] == listed
        return listed

    exercise_recommendation(admin, "brand", {"brandId": brand["id"], "brandName": brand["name"]},
                            "brandName", visible)


@pytest.mark.parametrize("kind,listing,section", [
    ("newProduct", "/home/newProductList", "newProductList"),
    ("recommendProduct", "/home/hotProductList", "hotProductList"),
])
def test_home_recommended_product(anon, admin, product, kind, listing, section):
    def visible():
        listed = [p["name"] for p in home(anon, listing, pageSize=4)]
        assert [p["name"] for p in home(anon)[section]] == listed
        return listed

    exercise_recommendation(admin, kind, {"productId": product["id"], "productName": product["name"]},
                            "productName", visible)


def test_home_recommended_subject(anon, admin):
    # The seeded subjects have no showStatus and no endpoint sets one, so only the
    # administration side is observable.
    subject = admin.data("/subject/listAll")[0]
    name = token_word()  # the recommendation row keeps its own copy of the title
    body = {"subjectId": subject["id"], "subjectName": name}
    exercise_recommendation(admin, "recommendSubject", body, "subjectName", None)


def test_home_recommended_product_pages(anon):
    first = [p["id"] for p in home(anon, "/home/recommendProductList", pageSize=2, pageNum=1)]
    second = [p["id"] for p in home(anon, "/home/recommendProductList", pageSize=2, pageNum=2)]
    assert len(first) == 2 and len(second) == 2 and not set(first) & set(second)


def test_subjects(anon, admin):
    everything = admin.data("/subject/listAll")
    subject = everything[0]
    rows = admin.data("/subject/list", keyword=subject["title"], pageSize=ALL)["list"]
    assert subject["id"] in [r["id"] for r in rows]
    listed = home(anon, "/home/subjectList", cateId=subject["categoryId"], pageSize=ALL)
    assert all(s["categoryId"] == subject["categoryId"] and s["showStatus"] == 1 for s in listed)


def test_preference_areas(admin):
    assert admin.data("/prefrenceArea/listAll")


# -- flash sales ------------------------------------------------------------------------

def new_flash(admin):
    title = token_word()
    assert admin.do("/flash/create", json={"title": title, "startDate": "2089-01-01", "endDate": "2089-02-01",
                                           "status": 0}) == 1
    return admin.find("/flash/list", "title", title, keyword=title)


def new_session(admin):
    name = token_word()
    assert admin.do("/flashSession/create", json={"name": name, "startTime": "2089-01-01T08:00:00+08:00",
                                                  "endTime": "2089-01-01T10:00:00+08:00",
                                                  "status": 1}) == 1
    return next(s for s in admin.data("/flashSession/list") if s["name"] == name)


def test_flash_promotion_crud(admin):
    flash = new_flash(admin)
    assert admin.do(f"/flash/update/status/{flash['id']}", params={"status": 1}) == 1
    assert admin.data(f"/flash/{flash['id']}")["status"] == 1
    title = token_word()
    assert admin.do(f"/flash/update/{flash['id']}", json=dict(flash, title=title, status=0)) == 1
    assert admin.data(f"/flash/{flash['id']}")["title"] == title
    assert admin.do(f"/flash/delete/{flash['id']}") == 1
    assert admin.data(f"/flash/{flash['id']}") is None


def test_flash_session_crud_and_relations(admin, product):
    flash, session = new_flash(admin), new_session(admin)
    relation = {"flashPromotionId": flash["id"], "flashPromotionSessionId": session["id"],
                "productId": product["id"], "flashPromotionPrice": 50, "flashPromotionCount": 5,
                "flashPromotionLimit": 1, "sort": 0}
    try:
        assert admin.do("/flashProductRelation/create", json=[relation]) == 1
        params = {"flashPromotionId": flash["id"], "flashPromotionSessionId": session["id"]}
        page = admin.data("/flashProductRelation/list", **params)
        row = page["list"][0]
        assert page["total"] == 1 and row["product"]["name"] == product["name"]
        chosen = next(s for s in admin.data("/flashSession/selectList", flashPromotionId=flash["id"])
                      if s["id"] == session["id"])
        assert chosen["productCount"] == 1

        assert admin.do(f"/flashProductRelation/update/{row['id']}",
                        json=dict(relation, id=row["id"], flashPromotionPrice=40)) == 1
        assert admin.data(f"/flashProductRelation/{row['id']}")["flashPromotionPrice"] == 40
        assert admin.do(f"/flashProductRelation/delete/{row['id']}") == 1
        assert admin.data("/flashProductRelation/list", **params)["total"] == 0

        name = token_word()
        assert admin.do(f"/flashSession/update/{session['id']}", json=dict(session, name=name)) == 1
        assert admin.data(f"/flashSession/{session['id']}")["name"] == name
        assert admin.do(f"/flashSession/update/status/{session['id']}", params={"status": 0}) == 1
        assert session["id"] not in [s["id"] for s in
                                     admin.data("/flashSession/selectList", flashPromotionId=flash["id"])]
    finally:
        assert admin.do(f"/flashSession/delete/{session['id']}") == 1
        admin.do(f"/flash/delete/{flash['id']}")
    assert admin.data(f"/flashSession/{session['id']}") is None
