import html
import os
import random
import re
import time

import httpx
import pytest

BASE_URL = os.environ.get("BASE_URL", "http://127.0.0.1:21080").rstrip("/")
ROOT = "/tools.descartes.teastore.webui"
READY_TIMEOUT = float(os.environ.get("READY_TIMEOUT", "600"))


def text(fragment):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", fragment)).split())


class Page:
    def __init__(self, response):
        self.r = response
        self.status = response.status_code
        self.html = re.sub(r"<!--.*?-->", "", response.text, flags=re.S)

    @property
    def location(self):
        """Redirect target relative to the web application root."""
        value = self.r.headers.get("location", "")
        value = re.sub(r"^https?://[^/]+", "", value)
        return value[len(ROOT):] if value.startswith(ROOT) else value

    @property
    def title(self):
        m = re.search(r"<title>(.*?)</title>", self.html, re.S)
        return text(m.group(1)) if m else None

    def headings(self, level=2):
        return [text(h) for h in re.findall(rf"<h{level}[^>]*>(.*?)</h{level}>", self.html, re.S)]

    def categories(self):
        """(id, name) pairs of the sidebar."""
        found = re.findall(r'href="[^"]*category\?category=(\d+)&(?:amp;)?page=1"\s*class="menulink"[^>]*>(.*?)<br>',
                           self.html, re.S)
        return [(int(i), text(n)) for i, n in found]

    def listed(self):
        """Products of a category page as dicts, advertisements excluded."""
        body = self.html.split('class="minipage-title"', 1)[-1]
        found = re.findall(r'name="productid" value="(\d+)".*?<b>(.*?)</b>\s*<br>\s*<span>\s*Price:\s*([\d.,]+)',
                           body, re.S)
        return [{"id": int(i), "name": text(n), "price": float(p.replace(",", ""))} for i, n, p in found]

    def pages(self):
        block = re.findall(r"<li>\s*<a[^>]*category\?category=\d+&(?:amp;)?page=\d+[^>]*>(.*?)</a>", self.html, re.S)
        return [text(b) for b in block]

    def rows(self):
        """Table rows as lists of cell texts."""
        return [[text(c) for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row, re.S)]
                for row in re.findall(r"<tr[^>]*>(.*?)</tr>", self.html, re.S)]

    def cart(self):
        """{product id: quantity} of the cart table."""
        return {int(i): int(q) for i, q in
                re.findall(r'name="orderitem_(\d+)"\s*type="number"\s*class="quantity"\s*value="(-?\d+)"', self.html)}

    def cart_total(self):
        m = re.search(r"Total:\s*(-?[\d.,]+)", self.html)
        return float(m.group(1).replace(",", "")) if m else None

    @property
    def signed_in(self):
        return f'href="{ROOT}/login"' not in self.html


class Shop:
    """One browser session."""

    def __init__(self):
        self.client = httpx.Client(base_url=BASE_URL + ROOT, timeout=60)

    def get(self, path, **kw):
        return Page(self.client.get(path, **kw))

    def post(self, path, data=None, **kw):
        return Page(self.client.post(path, data=data or {}, **kw))

    def login(self, user, password="password", referer=""):
        return self.post("/loginAction", {"username": user, "password": password, "referer": referer})

    def logout(self):
        return self.post("/loginAction", {"logout": ""})

    def add(self, product_id):
        return self.post("/cartAction", {"productid": str(product_id), "addToCart": "Add to Cart"})

    def action(self, **fields):
        return self.post("/cartAction", fields)

    def cart(self):
        return self.get("/cart")

    def message(self, redirect):
        """The one-time message shown on the page a redirect leads to."""
        page = self.get(redirect.location or "/")
        m = re.findall(r'class="alert[^"]*"[^>]*>(.*?)</div>', page.html, re.S)
        return " ".join(re.sub(r"^.*?(Success!|Warning!)\s*", "", text(x)) for x in m)


ORDER_FORM = {"firstname": "Ada", "lastname": "Lovelace", "address1": "1 Test Street", "address2": "Testville",
              "cardtype": "volvo", "cardnumber": "4111111111111111", "expirydate": "12/2030", "confirm": "Confirm"}


@pytest.fixture(scope="session", autouse=True)
def ready():
    deadline = time.time() + READY_TIMEOUT
    while True:
        try:
            shop = Shop()
            status = shop.get("/status")
            flat = text(status.html)
            if "OK and populated" in flat and "OK and trained" in flat and len(shop.get("/").categories()) == 5:
                return
            state = f"status {status.status}, not populated"
        except httpx.HTTPError as e:
            state = repr(e)
        if time.time() > deadline:
            pytest.exit(f"system not ready: {state}", returncode=2)
        time.sleep(5)


@pytest.fixture
def shop():
    return Shop()


@pytest.fixture
def user():
    """A seeded account; orders accumulate, so tests compare before and after."""
    return f"user{random.randrange(10, 90)}"


@pytest.fixture
def member(shop, user):
    assert shop.login(user).location == "/"
    return shop


@pytest.fixture(scope="session")
def catalogue():
    home = Shop().get("/")
    cats = home.categories()
    first = Shop().get(f"/category?category={cats[0][0]}&page=1")
    return {"categories": cats, "products": first.listed()}


def pytest_collection_modifyitems(config, items):
    if os.environ.get("REVERSE_ORDER") == "1":
        items.reverse()
