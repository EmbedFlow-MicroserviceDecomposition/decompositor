import os
import random
import string
import time
import uuid

import httpx
import pytest

BASE_URL = os.environ.get("BASE_URL", "http://127.0.0.1:22000").rstrip("/")


def _url(var, prefix):
    return os.environ.get(var, f"{BASE_URL}/{prefix}").rstrip("/")


URLS = {
    "admin": _url("ADMIN_BASE_URL", "mall-admin"),
    "portal": _url("PORTAL_BASE_URL", "mall-portal"),
    "search": _url("SEARCH_BASE_URL", "mall-search"),
    "auth": _url("AUTH_BASE_URL", "mall-auth"),
    "demo": _url("DEMO_BASE_URL", "mall-demo"),
}
ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "macro123")
READY_TIMEOUT = float(os.environ.get("READY_TIMEOUT", "300"))
ASYNC_TIMEOUT = float(os.environ.get("ASYNC_TIMEOUT", "150"))
ALL = 100000  # page size large enough to return every row, however dirty the data


def token_word(n=12):
    """A random letters-only word: unique, and kept whole by the search analyzer."""
    return "q" + "".join(random.SystemRandom().choice(string.ascii_lowercase) for _ in range(n))


def phone():
    return "1" + "".join(random.SystemRandom().choice(string.digits) for _ in range(10))


def ok(response):
    """The data of a successful call."""
    where = f"{response.request.method} {response.request.url}"
    assert response.status_code == 200, f"{where}: HTTP {response.status_code}"
    body = response.json()
    assert body["code"] == 200, f"{where}: {body}"
    return body.get("data")


def failed(response, code=500):
    """An application-level refusal with the given result code."""
    where = f"{response.request.method} {response.request.url}"
    assert response.status_code == 200, f"{where}: HTTP {response.status_code}"
    body = response.json()
    assert body["code"] == code, f"{where}: expected {code}, got {body}"
    return body


def rejected(response):
    """Any refusal, whatever form the framework gives it."""
    if response.status_code >= 400:
        return
    assert response.json().get("code") != 200, f"{response.request.url}: unexpectedly succeeded"


def poll(check, timeout=30, interval=1.0, what="condition"):
    deadline = time.time() + timeout
    while True:
        value = check()
        if value:
            return value
        assert time.time() < deadline, f"timed out waiting for {what}"
        time.sleep(interval)


class Service:
    def __init__(self, http, name, token=None):
        self.http, self.name, self.token = http, name, token

    def request(self, method, path, **kw):
        headers = dict(kw.pop("headers", {}))
        if self.token:
            headers.setdefault("Authorization", f"Bearer {self.token}")
        return self.http.request(method, URLS[self.name] + path, headers=headers, **kw)

    def get(self, path, **params):
        # httpx drops a query string written into the path when params is an empty dict.
        return self.request("GET", path, params=params or None)

    def post(self, path, **kw):
        return self.request("POST", path, **kw)

    def data(self, path, **params):
        return ok(self.get(path, **params))

    def do(self, path, **kw):
        return ok(self.post(path, **kw))


class Admin(Service):
    """An admin session plus the catalogue factories the flows need."""

    def __init__(self, http, token):
        super().__init__(http, "admin", token)

    def find(self, path, key, value, **params):
        params.setdefault("pageSize", ALL)
        data = self.data(path, **params)
        rows = data["list"] if isinstance(data, dict) else data
        found = [r for r in rows if r.get(key) == value]
        assert len(found) == 1, f"{path}: expected one row with {key}={value}, got {len(found)}"
        return found[0]

    def new_brand(self, **fields):
        body = {"name": token_word(), "firstLetter": "Q", "logo": "http://example.test/logo.png",
                "sort": 0, "showStatus": 1, "factoryStatus": 1}
        body.update(fields)
        assert self.do("/brand/create", json=body) == 1
        return self.find("/brand/list", "name", body["name"], keyword=body["name"])

    def new_category(self, parent=0, attributes=(), **fields):
        body = {"parentId": parent, "name": token_word(), "productUnit": "pc", "navStatus": 0,
                "showStatus": 1, "sort": 0, "productAttributeIdList": list(attributes)}
        body.update(fields)
        assert self.do("/productCategory/create", json=body) == 1
        return self.find(f"/productCategory/list/{parent}", "name", body["name"])

    def new_attribute_category(self):
        name = token_word()
        assert self.do("/productAttribute/category/create", params={"name": name}) == 1
        return self.find("/productAttribute/category/list", "name", name)

    def new_attribute(self, category_id, kind, **fields):
        """kind 0 is a specification, 1 a parameter."""
        body = {"productAttributeCategoryId": category_id, "name": token_word(), "selectType": 1,
                "inputType": 1, "inputList": "red,blue", "sort": 0, "filterType": 0, "searchType": 0,
                "relatedStatus": 0, "handAddStatus": 0, "type": kind}
        body.update(fields)
        assert self.do("/productAttribute/create", json=body) == 1
        return self.find(f"/productAttribute/list/{category_id}", "name", body["name"], type=kind)

    def new_product(self, brand=None, category=None, skus=((100, 50, None),), **fields):
        """skus: (price, stock, promotion price) triples."""
        brand = brand or self.new_brand()
        category = category or self.new_category()
        name = fields.get("name") or token_word()
        attribute_category = fields.get("productAttributeCategoryId") or self.new_attribute_category()["id"]
        body = {
            "brandId": brand["id"], "brandName": brand["name"], "productCategoryId": category["id"],
            "productCategoryName": category["name"], "productAttributeCategoryId": attribute_category,
            "name": name, "subTitle": "sub " + name, "keywords": name, "productSn": "SN" + token_word(),
            "pic": "http://example.test/p.png", "price": skus[0][0], "originalPrice": skus[0][0],
            "stock": sum(s[1] for s in skus), "sale": 0, "sort": 0, "publishStatus": 1, "deleteStatus": 0,
            "newStatus": 0, "recommandStatus": 0, "verifyStatus": 0, "promotionType": 0, "giftPoint": 0,
            "giftGrowth": 0,
            "skuStockList": [
                {"skuCode": f"{token_word()}-{i}", "price": price, "stock": stock, "lockStock": 0,
                 "promotionPrice": promo if promo is not None else price,
                 "spData": '[{"key":"colour","value":"c%d"}]' % i}
                for i, (price, stock, promo) in enumerate(skus)],
            "productLadderList": [], "productFullReductionList": [], "memberPriceList": [],
            "productAttributeValueList": [], "subjectProductRelationList": [],
            "prefrenceAreaProductRelationList": [],
        }
        body.update(fields)
        assert self.do("/product/create", json=body) == 1
        if body["deleteStatus"] == 1:
            return body
        row = self.find("/product/list", "productSn", body["productSn"], productSn=body["productSn"])
        if any(s[2] is not None for s in skus):
            # /product/create drops the SKU promotion price; only /product/update stores it.
            saved = {s["skuCode"]: s["id"] for s in self.skus(row["id"])}
            for sku in body["skuStockList"]:
                sku.update(id=saved[sku["skuCode"]], productId=row["id"])
            assert self.do(f"/product/update/{row['id']}", json=body) == 1
        row["skus"] = sorted(self.skus(row["id"]), key=lambda s: s["price"])
        return row

    def skus(self, product_id):
        return self.data(f"/sku/{product_id}")

    def sku(self, product):
        return self.skus(product["id"])[0]

    def new_coupon(self, amount=10, min_point=0, use_type=0, **fields):
        body = {"type": 0, "name": token_word(), "platform": 0, "amount": amount, "perLimit": 1,
                "minPoint": min_point, "startTime": "2020-01-01T00:00:00+08:00",
                "endTime": "2090-01-01T00:00:00+08:00", "enableTime": "2020-01-01T00:00:00+08:00",
                "useType": use_type, "publishCount": 100, "memberLevel": 0,
                "productRelationList": [], "productCategoryRelationList": []}
        body.update(fields)
        assert self.do("/coupon/create", json=body) == 1
        return self.find("/coupon/list", "name", body["name"], name=body["name"])

    def order(self, order_id):
        return self.data(f"/order/{order_id}")


class Member(Service):
    def __init__(self, http, token, username, password, telephone):
        super().__init__(http, "portal", token)
        self.username, self.password, self.telephone = username, password, telephone

    def info(self):
        return self.data("/sso/info")

    def new_address(self, **fields):
        body = {"name": token_word(), "phoneNumber": phone(), "defaultStatus": 0, "postCode": "10000",
                "province": "p", "city": "c", "region": "r", "detailAddress": "street 1"}
        body.update(fields)
        assert self.do("/member/address/add", json=body) == 1
        return next(a for a in self.data("/member/address/list") if a["name"] == body["name"])

    def cart(self):
        return self.data("/cart/list")

    def add_to_cart(self, product, sku=None, quantity=1, **fields):
        sku = sku or product["skus"][0]
        body = {"productId": product["id"], "productSkuId": sku["id"], "quantity": quantity,
                "price": sku["price"], "productName": product["name"], "productSn": product["productSn"],
                "productSkuCode": sku["skuCode"], "productBrand": product["brandName"],
                "productCategoryId": product["productCategoryId"], "productAttr": sku["spData"],
                "productPic": product["pic"]}
        body.update(fields)
        assert self.do("/cart/add", json=body) == 1
        return next(c for c in self.cart() if c["productSkuId"] == sku["id"])

    def order_from(self, cart_ids, address=None, **fields):
        address = address or self.new_address()
        body = {"memberReceiveAddressId": address["id"], "payType": 1, "cartIds": cart_ids}
        body.update(fields)
        return self.post("/order/generateOrder", json=body)

    def place_order(self, product, quantity=1, **fields):
        item = self.add_to_cart(product, quantity=quantity)
        return ok(self.order_from([item["id"]], **fields))["order"]

    def order(self, order_id):
        return self.data(f"/order/detail/{order_id}")

    def pay(self, order_id, pay_type=1):
        return self.do("/order/paySuccess", params={"orderId": order_id, "payType": pay_type})


def login_admin(http, username, password):
    data = ok(http.post(URLS["admin"] + "/admin/login", json={"username": username, "password": password}))
    return Admin(http, data["token"])


def login_member(http, username, password, telephone=None):
    data = ok(http.post(URLS["portal"] + "/sso/login", data={"username": username, "password": password}))
    return Member(http, data["token"], username, password, telephone)


def register_member(http):
    username, password, telephone = token_word(), "pw-" + uuid.uuid4().hex[:8], phone()
    code = ok(http.get(URLS["portal"] + "/sso/getAuthCode", params={"telephone": telephone}))
    ok(http.post(URLS["portal"] + "/sso/register", data={
        "username": username, "password": password, "telephone": telephone, "authCode": code}))
    return login_member(http, username, password, telephone)


@pytest.fixture(scope="session")
def http():
    with httpx.Client(timeout=60) as client:
        deadline = time.time() + READY_TIMEOUT
        state = None
        while True:
            try:
                admin = login_admin(client, ADMIN_USERNAME, ADMIN_PASSWORD)
                member = register_member(client)
                admin.data("/brand/listAll")
                member.data("/cart/list")
                ok(client.get(URLS["search"] + "/esProduct/search/simple", params={"keyword": "x"}))
                ok(client.get(URLS["demo"] + "/feign/search/justSearch", params={"keyword": "x"}))
                ok(client.post(URLS["auth"] + "/auth/login", data={
                    "clientId": "portal-app", "username": member.username, "password": member.password}))
                ok(client.post(URLS["auth"] + "/auth/login", data={
                    "clientId": "admin-app", "username": ADMIN_USERNAME, "password": ADMIN_PASSWORD}))
                break
            except (httpx.HTTPError, AssertionError, ValueError, KeyError) as e:
                state = repr(e)
            if time.time() > deadline:
                pytest.exit(f"system not ready: {state}", returncode=2)
            time.sleep(3)
        yield client


@pytest.fixture(scope="session")
def admin(http):
    return login_admin(http, ADMIN_USERNAME, ADMIN_PASSWORD)


@pytest.fixture(scope="session", autouse=True)
def order_timeout(admin):
    """Unpaid orders expire after one minute while the suite runs.

    Each order queues a delayed cancellation with the timeout in force, and the queue only
    expires its head, so every order of the suite must use the same short delay.
    """
    original = admin.data("/orderSetting/1")
    short = dict(original, normalOrderOvertime=1)
    admin.do("/orderSetting/update/1", json=short)
    yield short
    if original["normalOrderOvertime"] <= 1:  # left over from an interrupted run
        original["normalOrderOvertime"] = 120
    admin.do("/orderSetting/update/1", json=original)


@pytest.fixture
def anon(http):
    return {name: Service(http, name) for name in URLS}


@pytest.fixture
def member(http):
    return register_member(http)


@pytest.fixture
def product(admin):
    return admin.new_product()
