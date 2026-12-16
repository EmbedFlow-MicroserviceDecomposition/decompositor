"""Brand following, product favourites and browsing history (stored in MongoDB)."""
import pytest

from conftest import failed, register_member, rejected, token_word


def page(member, base, **params):
    return member.data(f"{base}/list", **params)


@pytest.mark.parametrize("base,key,label", [
    ("/member/attention", "brandId", "brandName"),
    ("/member/productCollection", "productId", "productName"),
])
def test_follow_and_favourite(http, member, base, key, label):
    body = {key: 1, label: token_word()}
    assert member.do(f"{base}/add", json=body) == 1
    failed(member.post(f"{base}/add", json=body))
    assert member.data(f"{base}/detail", **{key: 1})[label] == body[label]
    assert member.do(f"{base}/add", json={key: 2, label: "second"}) == 1
    first = page(member, base, pageSize=1)
    assert first["total"] == 2 and first["totalPage"] == 2 and len(first["list"]) == 1
    assert page(register_member(http), base)["total"] == 0

    assert member.do(f"{base}/delete", params={key: 1}) == 1
    failed(member.post(f"{base}/delete", params={key: 1}))
    assert member.data(f"{base}/detail", **{key: 1}) is None
    member.do(f"{base}/clear")
    assert page(member, base)["total"] == 0


def test_read_history(member):
    base = "/member/readHistory"
    for i in (1, 2, 3):
        assert member.do(f"{base}/create", json={"productId": i, "productName": f"p{i}"}) == 1
    rows = page(member, base, pageSize=10)["list"]
    assert [r["productId"] for r in rows] == [3, 2, 1]
    assert member.do(f"{base}/delete", params={"ids": [rows[0]["id"], rows[1]["id"]]}) == 2
    assert [r["productId"] for r in page(member, base)["list"]] == [1]
    member.do(f"{base}/clear")
    assert page(member, base)["total"] == 0


@pytest.mark.quirk
def test_read_history_delete_reports_unknown_ids_as_deleted(member):
    assert member.do("/member/readHistory/delete", params={"ids": ["nothing"]}) == 1


@pytest.mark.quirk
def test_page_zero_is_a_server_error(member):
    rejected(member.get("/member/readHistory/list", pageNum=0))
