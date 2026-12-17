import os
import re
import secrets
import time

import httpx
import pytest

BASE_URL = os.environ.get("BASE_URL", "http://127.0.0.1:20114").rstrip("/")
# Keycloak is identity infrastructure in both the original and the monolith environment.
TOKEN_URL = os.environ.get("TOKEN_URL", f"{BASE_URL}/realms/Yas/protocol/openid-connect/token")
TOKEN_HOST = os.environ.get("TOKEN_HOST", "identity")
CLIENT_ID = os.environ.get("CLIENT_ID", "swagger-ui")
ADMIN_USER = os.environ.get("ADMIN_USER", "admin")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "password")
# Test-only HTTP receiver for webhook deliveries: how the tests read it, and how the system reaches it.
WEBHOOK_SINK_URL = os.environ.get("WEBHOOK_SINK_URL", "http://127.0.0.1:20115").rstrip("/")
WEBHOOK_SINK_TARGET = os.environ.get("WEBHOOK_SINK_TARGET", "http://webhook-sink:8080").rstrip("/")

READY_TIMEOUT = float(os.environ.get("READY_TIMEOUT", "900"))
# How long changes may take to reach derived data (search index, webhooks, other services).
SETTLE_TIMEOUT = float(os.environ.get("SETTLE_TIMEOUT", "60"))
QUIET_PERIOD = float(os.environ.get("QUIET_PERIOD", "3"))

# A product that the sample data always contains.
SAMPLE_SLUG = "iphone-15"

_NUM_RE = re.compile(r"(?<=/)\d+(?=/|$)")
_EMAIL_RE = re.compile(r"(?<=/)[^/]+@[^/]+(?=/|$)")
_UNIQUE_RE = re.compile(r"(?<=/)[a-z]+-[0-9a-f]{10}(?=/|$)")


def unique(prefix="t"):
    """A short unique token, e.g. for names, slugs and SKUs."""
    return f"{prefix}-{secrets.token_hex(5)}"


# The runner reports the last request of a failed test as METHOD + route, never values.
_last = {}


def _remember(request):
    path = _UNIQUE_RE.sub("{key}", _EMAIL_RE.sub("{email}", _NUM_RE.sub("{id}", request.url.path)))
    _last["op"] = f"{request.method} {path}"


def _remember_response(response):
    _last["status"] = response.status_code


def settle(read, done, timeout=None, interval=1.0):
    """Poll read() until done(value) is true or the timeout passes; return the last value."""
    deadline = time.time() + (SETTLE_TIMEOUT if timeout is None else timeout)
    while True:
        value = read()
        if done(value) or time.time() > deadline:
            return value
        time.sleep(interval)


def quietly(read):
    """Read after giving the system time to (wrongly) change something."""
    time.sleep(QUIET_PERIOD)
    return read()


class Client:
    """HTTP client for one caller: anonymous, a customer, or an administrator."""

    def __init__(self, http, token=None, username=None, password=None):
        self.http = http
        self.token = token
        self.username = username
        self.password = password

    def _headers(self, headers):
        h = dict(headers or {})
        if self.token:
            h.setdefault("Authorization", f"Bearer {self.token}")
        return h

    def request(self, method, path, headers=None, **kw):
        return self.http.request(method, path, headers=self._headers(headers), **kw)

    def get(self, path, **kw):
        return self.request("GET", path, **kw)

    def post(self, path, **kw):
        return self.request("POST", path, **kw)

    def put(self, path, **kw):
        return self.request("PUT", path, **kw)

    def patch(self, path, **kw):
        return self.request("PATCH", path, **kw)

    def delete(self, path, **kw):
        return self.request("DELETE", path, **kw)

    def ok(self, path, **kw):
        r = self.get(path, **kw)
        assert r.status_code == 200, f"GET {path}: {r.status_code}"
        return r.json() if r.content else None


def fetch_token(http, username, password):
    r = http.post(TOKEN_URL, headers={"Host": TOKEN_HOST},
                  data={"grant_type": "password", "client_id": CLIENT_ID, "username": username, "password": password})
    assert r.status_code == 200, f"token for {username}: {r.status_code}"
    return r.json()["access_token"]


class Shop:
    """Factory for callers."""

    def __init__(self, http, admin_token):
        self.http = http
        self.anonymous = Client(http)
        self.admin = Client(http, admin_token, ADMIN_USER, ADMIN_PASSWORD)

    def new_customer(self, **fields):
        """Create a customer account through the backoffice and log in as it."""
        name = unique("cust")
        body = {"username": name, "email": f"{name}@example.com", "firstName": "Test", "lastName": name,
                "password": "Passw0rd!", "role": "CUSTOMER"}
        body.update(fields)
        r = self.admin.post("/customer/backoffice/customers", json=body)
        assert r.status_code == 201, f"create customer: {r.status_code}"
        token = fetch_token(self.http, body["username"], body["password"])
        customer = Client(self.http, token, body["username"], body["password"])
        customer.profile = body
        return customer


def _ensure_sample_data(http):
    """Load the sample catalogue only if it is missing, so concurrent sessions do not wipe each other."""
    r = http.get(f"/product/storefront/product/{SAMPLE_SLUG}")
    if r.status_code != 200:
        r = http.post("/sampledata/storefront/sampledata", json={})
        assert r.status_code == 200, f"sample data: {r.status_code}"


def _wait_until_ready(http):
    """Ready when a token can be issued, the catalogue is served and searchable, and customers can be created."""
    deadline = time.time() + READY_TIMEOUT
    state = None
    while time.time() < deadline:
        try:
            token = fetch_token(http, ADMIN_USER, ADMIN_PASSWORD)
            _ensure_sample_data(http)
            shop = Shop(http, token)
            search = shop.anonymous.get("/search/storefront/catalog-search", params={"keyword": "iphone"})
            checks = (http.get(f"/product/storefront/product/{SAMPLE_SLUG}").status_code, search.status_code,
                      search.json().get("totalElements", 0) > 0 if search.status_code == 200 else False)
            if checks == (200, 200, True):
                shop.new_customer()
                return token
            state = checks
        except (httpx.HTTPError, AssertionError, KeyError, ValueError) as e:
            state = repr(e)[:160]
        time.sleep(5)
    pytest.exit(f"system not ready: {state}", returncode=2)


@pytest.fixture(scope="session")
def http():
    hooks = {"request": [_remember], "response": [_remember_response]}
    with httpx.Client(base_url=BASE_URL, timeout=60, event_hooks=hooks) as c:
        c.admin_token = _wait_until_ready(c)
        yield c


@pytest.fixture(scope="session")
def shop(http):
    return Shop(http, http.admin_token)


@pytest.fixture
def admin(shop):
    # Tokens expire; fetch a fresh one per test so long runs do not fail on expiry.
    return Client(shop.http, fetch_token(shop.http, ADMIN_USER, ADMIN_PASSWORD), ADMIN_USER, ADMIN_PASSWORD)


@pytest.fixture
def anonymous(shop):
    return shop.anonymous


@pytest.fixture
def customer(shop):
    return shop.new_customer()


@pytest.fixture
def sink():
    """The webhook receiver: read what the system delivered."""
    with httpx.Client(base_url=WEBHOOK_SINK_URL, timeout=30) as c:
        yield c


def pytest_collection_modifyitems(config, items):
    if os.environ.get("REVERSE") == "1":
        items.reverse()
    if os.environ.get("RUN_DESTRUCTIVE") != "1":
        skip = pytest.mark.skip(reason="destructive: set RUN_DESTRUCTIVE=1 and reset afterwards")
        for item in items:
            if "destructive" in item.keywords:
                item.add_marker(skip)


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    if call.when == "setup":
        _last.clear()
    outcome = yield
    report = outcome.get_result()
    if report.failed and "op" in _last:
        item.user_properties.append(("op", _last["op"]))
        item.user_properties.append(("status", str(_last.get("status", ""))))
