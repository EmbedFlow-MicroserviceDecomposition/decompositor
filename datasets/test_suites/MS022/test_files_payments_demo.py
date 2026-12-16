"""File upload, payment gateway callbacks, and the demo service's endpoints."""
import pytest

from conftest import ADMIN_PASSWORD, ADMIN_USERNAME, ALL, failed, ok, poll, rejected, token_word


def upload(service, name, content=b"hello"):
    return service.post("/minio/upload", files={"file": (name, content, "text/plain")})


def test_upload_and_delete_file(admin):
    name = token_word() + ".txt"
    data = ok(upload(admin, name))
    assert data["name"] == name and data["url"].endswith("/" + name)
    second = ok(upload(admin, token_word() + ".txt"))
    assert second["url"] != data["url"]
    object_name = "/".join(data["url"].split("/")[-2:])
    admin.do("/minio/delete", params={"objectName": object_name})


@pytest.mark.quirk
def test_upload_needs_no_login(anon):
    ok(upload(anon["admin"], token_word() + ".txt"))


def test_delete_file_requires_login(anon):
    failed(anon["admin"].post("/minio/delete", params={"objectName": "x"}), 401)


def test_oss_upload_policy(admin):
    policy = admin.data("/aliyun/oss/policy")
    for key in ("accessKeyId", "policy", "signature", "dir", "host", "callback"):
        assert policy[key]


def test_oss_callback_echoes_the_upload(admin):
    data = admin.do("/aliyun/oss/callback", data={
        "filename": "a/b.png", "size": "10", "mimeType": "image/png", "width": "2", "height": "3"})
    assert data["filename"].endswith("/a/b.png")
    assert (data["size"], data["mimeType"], data["width"], data["height"]) == ("10", "image/png", "2", "3")


@pytest.mark.quirk  # the handler returns the word "failure" as a view name, which surfaces as 404
def test_payment_notification_with_bad_signature_is_ignored(anon, member, product):
    order = member.place_order(product)
    r = anon["portal"].post("/alipay/notify", data={
        "out_trade_no": order["orderSn"], "trade_status": "TRADE_SUCCESS", "sign": "Zm9yZ2Vk",
        "sign_type": "RSA2"})
    assert r.status_code >= 400 or r.text == "failure"
    assert member.order(order["id"])["status"] == 0


# No merchant keys are configured, so the three calls below cannot reach a payment.

@pytest.mark.quirk
@pytest.mark.parametrize("path", ["/alipay/pay", "/alipay/webPay"])
def test_payment_page_fails_without_merchant_keys(anon, path):
    rejected(anon["portal"].get(path, outTradeNo=token_word(), subject="s", totalAmount="1.00"))


@pytest.mark.quirk
def test_payment_query_fails_without_merchant_keys(anon):
    r = anon["portal"].get("/alipay/query", outTradeNo=token_word())
    assert r.status_code >= 400 or r.json().get("data") is None


# -- demo service ----------------------------------------------------------------------

def demo_brand(anon, name):
    rows = anon["demo"].data("/brand/list", pageSize=ALL)["list"]
    return next(b for b in rows if b["name"] == name)


def test_demo_brand_crud(anon):
    demo, name = anon["demo"], token_word()
    flags = {"firstLetter": "Q", "showStatus": 1, "factoryStatus": 1}
    assert demo.do("/brand/create", json=dict(flags, name=name))["name"] == name
    row = demo_brand(anon, name)
    assert demo.data(f"/brand/{row['id']}")["name"] == name
    assert name in [b["name"] for b in demo.data("/brand/listAll")]
    renamed = token_word()
    demo.do(f"/brand/update/{row['id']}", json=dict(flags, name=renamed))
    assert demo.data(f"/brand/{row['id']}")["name"] == renamed
    demo.data(f"/brand/delete/{row['id']}")
    assert demo.data(f"/brand/{row['id']}") is None
    failed(demo.get(f"/brand/delete/{row['id']}"))


@pytest.mark.parametrize("body", [{"firstLetter": "Q"}, {"name": "n"},
                                  {"name": "n", "firstLetter": "n", "sort": -1}])
def test_demo_brand_validation(anon, body):
    rejected(anon["demo"].post("/brand/create", json=body))


@pytest.mark.quirk
def test_demo_brand_requires_the_optional_flags(anon):
    failed(anon["demo"].post("/brand/create", json={"name": token_word(), "firstLetter": "Q"}), 404)


def test_demo_default_page_size(anon):
    assert len(anon["demo"].data("/brand/list")["list"]) == 3


def test_demo_calls_admin(anon, admin):
    data = anon["demo"].do("/feign/admin/login",
                           json={"username": ADMIN_USERNAME, "password": ADMIN_PASSWORD})
    assert data["token"]
    failed(anon["demo"].post("/feign/admin/login", json={"username": ADMIN_USERNAME, "password": "bad"}))
    brand = admin.new_brand()
    assert brand["name"] in [b["name"] for b in anon["demo"].data("/feign/admin/getBrandList")]


def test_demo_calls_portal(anon, member, product):
    data = anon["demo"].do("/feign/portal/login",
                           params={"username": member.username, "password": member.password})
    item = member.add_to_cart(product)
    cart = ok(anon["demo"].request("GET", "/feign/portal/cartList",
                                   headers={"Authorization": "Bearer " + data["token"]}))
    assert [c["id"] for c in cart] == [item["id"]]


def test_demo_calls_search(anon, product):
    anon["search"].do(f"/esProduct/create/{product['id']}")
    poll(lambda: anon["demo"].data("/feign/search/justSearch", keyword=product["name"])["total"] == 1,
         what="demo search hit")
