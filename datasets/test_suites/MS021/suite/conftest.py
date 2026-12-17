import base64
import os
import re
import time
from decimal import Decimal
from urllib.parse import parse_qs, urljoin, urlsplit

import httpx
import pytest
from bs4 import BeautifulSoup

BASE_URL = os.environ.get("BASE_URL", "http://127.0.0.1:20210/tools.descartes.teastore.webui").rstrip("/")
READY_TIMEOUT = float(os.environ.get("READY_TIMEOUT", "900"))
REGENERATE_TIMEOUT = float(os.environ.get("REGENERATE_TIMEOUT", "1800"))
PASSWORD = "password"

# The generated catalogue: 5 categories of 100 products each.
CATEGORIES = [
    ("Black Tea", "Pure black tea and blends"),
    ("Green Tea", "From China and Japan"),
    ("Herbal Tea", "Helps when you feel sick"),
    ("Rooibos", "In many variations"),
    ("White Tea", "If green tea doesn't agree with you"),
]
PRODUCTS_PER_CATEGORY = 100
BLACK_TEA_FIRST = [("Earl Grey (loose)", Decimal("75.82")), ("Assam (loose)", Decimal("21.87")),
                   ("Darjeeling (loose)", Decimal("55.69")), ("Frisian Black Tee (loose)", Decimal("15.19"))]

_BASE_PATH = urlsplit(BASE_URL).path
_ID_RE = re.compile(r"(?<=[=_])\d+")


def text(el):
    return " ".join(el.get_text(" ").split()) if el is not None else ""


def money(s):
    return Decimal(re.search(r"-?\d+(?:\.\d+)?", s.replace(",", "")).group())


def is_png_data_uri(src):
    prefix = "data:image/png;base64,"
    if not src.startswith(prefix):
        return False
    return base64.b64decode(src[len(prefix):])[:8] == b"\x89PNG\r\n\x1a\n"


# The runner reports the last request of a failed test as METHOD + route, never values.
_last = {}


def _remember(request):
    path = request.url.path
    if path.startswith(_BASE_PATH):
        path = path[len(_BASE_PATH):] or "/"
    _last["op"] = f"{request.method} {path}"


def _remember_response(response):
    _last["status"] = response.status_code


class Page:
    def __init__(self, response):
        self.r = response
        self.status = response.status_code
        self.soup = BeautifulSoup(response.text, "html.parser")

    @property
    def title(self):
        return text(self.soup.title)

    def alerts(self):
        return [text(a).lstrip("× ").strip() for a in self.soup.select(".alert")]

    def select(self, css):
        return self.soup.select(css)

    def category_links(self):
        """{category name: href} from the sidebar."""
        links = {}
        for a in self.select("li.category-item a"):
            label = text(a)
            for name, _ in CATEGORIES:
                if label.startswith(name):
                    links[name] = a["href"]
        return links

    def products(self):
        """Product thumbnails as dicts: id, name, price, description, href, image."""
        out = []
        for t in self.select("div.thumbnail"):
            link = t.select_one("a[href*='product?id=']")
            spans = t.select("td.description span")
            out.append({
                "id": t.select_one("input[name=productid]")["value"],
                "name": text(t.select_one("td.description b")),
                "price": money(text(spans[0])),
                "description": text(spans[1]) if len(spans) > 1 else "",
                "href": link["href"],
                "image": t.select_one("img")["src"],
            })
        return out

    def pagination(self):
        return [text(a) for a in self.select("ul.pagination a")]

    def cart(self):
        """Cart lines {product id: (name, quantity, unit price, line total)} and the total."""
        lines = {}
        for qty in self.select("input[name^=orderitem_]"):
            row = qty.find_parent("tr")
            cells = [text(td) for td in row.select("td")]
            pid = qty["name"][len("orderitem_"):]
            prices = [money(c) for c in cells if re.fullmatch(r"\$?\s*\d+(\.\d+)?", c)]
            lines[pid] = (cells[1], int(qty["value"]), prices[-2], prices[-1])
        total = self.soup.find(string=re.compile(r"Total:"))
        return lines, (money(total.find_parent().get_text(" ")) if total else None)

    def logged_in(self):
        return any("logout" == i.get("name") for i in self.select("form[action*=loginAction] input, form[action*=loginAction] button"))

    def form_fields(self, action):
        form = self.soup.find("form", action=re.compile(action))
        return {i.get("name"): i.get("value") for i in form.select("input, select") if i.get("name")} if form else None


class Browser:
    """One visitor with their own cookies. Redirects are followed explicitly."""

    def __init__(self):
        hooks = {"request": [_remember], "response": [_remember_response]}
        self.c = httpx.Client(timeout=120, follow_redirects=False, event_hooks=hooks)

    def close(self):
        self.c.close()

    def url(self, path):
        if path.startswith("http"):
            return path
        if path.startswith(_BASE_PATH + "/") or path == _BASE_PATH:
            return urljoin(BASE_URL, path)
        return BASE_URL + "/" + path.lstrip("/")

    def get(self, path, **params):
        return self.c.get(self.url(path), params=params or None)

    def post(self, path, data):
        return self.c.post(self.url(path), data=data)

    def page(self, path, **params):
        return Page(self.get(path, **params))

    def follow(self, response, limit=5):
        """Follow redirects; return (list of redirect targets relative to the base, final Page)."""
        targets = []
        while response.status_code in (301, 302, 303, 307) and limit:
            location = response.headers["location"]
            targets.append(relative(location))
            response = self.c.get(urljoin(str(response.url), location))
            limit -= 1
        return targets, Page(response)

    def submit(self, path, data):
        return self.follow(self.post(path, data))

    # shop actions
    def home(self):
        return self.page("/")

    def category(self, name, page=1):
        href = self.home().category_links()[name]
        return self.page(set_query(href, page=page))

    def add_to_cart(self, product_id):
        return self.submit("cartAction", {"productid": product_id, "addToCart": "Add to Cart"})

    def login(self, user, password=PASSWORD, referer=None):
        data = {"username": user, "password": password}
        if referer is not None:
            data["referer"] = referer
        return self.submit("loginAction", data)

    def logout(self):
        return self.submit("loginAction", {"logout": ""})

    def is_logged_in(self):
        return self.get("profile").status_code == 200

    def cart(self):
        return self.page("cart").cart()


def relative(location):
    """A redirect target as a path relative to the application root, with its query."""
    parts = urlsplit(location)
    path = parts.path
    if path.startswith(_BASE_PATH):
        path = path[len(_BASE_PATH):]
    path = "/" + path.lstrip("/")
    return path + ("?" + parts.query if parts.query else "")


def set_query(href, **values):
    parts = urlsplit(href)
    query = {k: v[0] for k, v in parse_qs(parts.query).items()}
    query.update({k: str(v) for k, v in values.items()})
    return parts.path + "?" + "&".join(f"{k}={v}" for k, v in query.items())


def query_of(href):
    return {k: v[0] for k, v in parse_qs(urlsplit(href).query).items()}


def wait_until_usable(deadline_seconds):
    """The shop is usable when the catalogue is complete and a user can log in and see their profile."""
    deadline = time.time() + deadline_seconds
    state = None
    while time.time() < deadline:
        b = Browser()
        try:
            home = b.home()
            links = home.category_links()
            if home.status == 200 and len(links) == len(CATEGORIES):
                products = b.category("Black Tea").products()
                b.login("user1")
                profile = b.get("profile").status_code
                product = b.page(products[0]["href"]).status if products else None
                state = (len(products), profile, product)
                if state == (20, 200, 200) and is_png_data_uri(products[0]["image"]):
                    return
            else:
                state = ("home", home.status, len(links))
        except (httpx.HTTPError, KeyError, IndexError, AttributeError, TypeError) as e:
            state = repr(e)[:120]
        finally:
            b.close()
        time.sleep(5)
    pytest.exit(f"system not ready: {state}", returncode=2)


@pytest.fixture(scope="session", autouse=True)
def ready():
    wait_until_usable(READY_TIMEOUT)


@pytest.fixture
def browser():
    b = Browser()
    yield b
    b.close()


@pytest.fixture
def new_browser():
    made = []

    def make():
        made.append(Browser())
        return made[-1]
    yield make
    for b in made:
        b.close()


def pytest_collection_modifyitems(config, items):
    if os.environ.get("REVERSE") == "1":
        items.reverse()


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    if call.when == "setup":
        _last.clear()
    outcome = yield
    report = outcome.get_result()
    if report.failed and "op" in _last:
        item.user_properties.append(("op", _last["op"]))
        item.user_properties.append(("status", str(_last.get("status", ""))))
