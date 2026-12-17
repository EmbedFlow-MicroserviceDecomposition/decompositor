import os
import re
import secrets
import time
from decimal import ROUND_HALF_UP, Decimal

import httpx
import pytest

BASE_URL = os.environ.get("BASE_URL", "http://127.0.0.1:20400").rstrip("/")
READY_TIMEOUT = float(os.environ.get("READY_TIMEOUT", "600"))
# How long a write may take to show up in derived statistics.
SETTLE_TIMEOUT = float(os.environ.get("SETTLE_TIMEOUT", "20"))

# The browser client of the bundled UI: id "browser", empty secret.
BROWSER = {"Authorization": "Basic YnJvd3Nlcjo="}
PASSWORD = "secret1"

# Fixed rates served by the exchange-rates stub (USD base).
RATES = {"USD": Decimal("1"), "EUR": Decimal("0.8"), "RUB": Decimal("80")}
PERIOD_DAYS = {"YEAR": 365.2425, "QUARTER": 91.3106, "MONTH": 30.4368, "DAY": 1, "HOUR": 0.0416}

NAME_PREFIX = "pm"
_NAME_RE = re.compile(NAME_PREFIX + r"[0-9a-z]{1,18}")


def unique_name(length=14):
    """A fresh username of the given length. Short names are random and can collide."""
    if length < 8:
        return "".join(secrets.choice("abcdefghijklmnopqrstuvwxyz0123456789") for _ in range(length))
    return (NAME_PREFIX + secrets.token_hex(10))[:length]


def item(title, amount, currency="USD", period="MONTH", icon="wallet"):
    return {"title": title, "amount": amount, "currency": currency, "period": period, "icon": icon}


def saving(amount=0, currency="USD", interest=0, deposit=False, capitalization=False):
    return {"amount": amount, "currency": currency, "interest": interest,
            "deposit": deposit, "capitalization": capitalization}


def to_usd(amount, currency):
    ratio = (RATES["USD"] / RATES[currency]).quantize(Decimal("0.0001"), ROUND_HALF_UP)
    return Decimal(str(amount)) * ratio


def daily(amount, currency, period):
    """An item amount normalised to USD per day, rounded like the original system."""
    return (to_usd(amount, currency) / Decimal(PERIOD_DAYS[period])).quantize(Decimal("0.0001"), ROUND_HALF_UP)


def dec(value):
    return Decimal(str(value))


# The runner reports the last request of a failed test as METHOD + route, never values.
_last = {}


def _remember(request):
    path = _NAME_RE.sub("{name}", request.url.path)
    _last["op"] = f"{request.method} {path}"


def _remember_response(response):
    _last["status"] = response.status_code


class Api:
    def __init__(self, client):
        self.c = client

    def signup(self, username=None, password=PASSWORD):
        return self.c.post("/accounts/", json={"username": username or unique_name(), "password": password})

    def token(self, username, password=PASSWORD, **fields):
        data = {"grant_type": "password", "username": username, "password": password, "scope": "ui", **fields}
        return self.c.post("/uaa/oauth/token", data=data, headers=BROWSER)

    def refresh(self, refresh_token):
        return self.c.post("/uaa/oauth/token", headers=BROWSER,
                           data={"grant_type": "refresh_token", "refresh_token": refresh_token})

    def new_user(self):
        """Sign up a fresh user and log in. Returns a User."""
        name = unique_name()
        r = self.signup(name)
        assert r.status_code == 200, f"signup: {r.status_code}"
        r = self.token(name)
        assert r.status_code == 200, f"token: {r.status_code}"
        return User(self.c, name, r.json())


class User:
    def __init__(self, client, name, token):
        self.c = client
        self.name = name
        self.token = token
        self.headers = {"Authorization": f"Bearer {token['access_token']}"}

    def request(self, method, path, headers=None, **kw):
        return self.c.request(method, path, headers={**self.headers, **(headers or {})}, **kw)

    def get(self, path, **kw):
        return self.request("GET", path, **kw)

    def put(self, path, **kw):
        return self.request("PUT", path, **kw)

    def post(self, path, **kw):
        return self.request("POST", path, **kw)

    def ok(self, path):
        r = self.get(path)
        assert r.status_code == 200, f"GET {path}: {r.status_code}"
        return r.json() if r.content else None

    def save_account(self, body):
        r = self.put("/accounts/current", json=body)
        assert r.status_code == 200, f"PUT account: {r.status_code}"

    def statistics(self, until=None):
        """Current statistics; with `until`, wait for a result that satisfies it."""
        deadline = time.time() + SETTLE_TIMEOUT
        while True:
            points = self.ok("/statistics/current")
            if until is None or until(points) or time.time() > deadline:
                return points
            time.sleep(0.5)


def latest(points):
    """The data point of the most recent day."""
    return max(points, key=lambda p: p["id"]["date"]) if points else None


@pytest.fixture(scope="session")
def client():
    hooks = {"request": [_remember], "response": [_remember_response]}
    with httpx.Client(base_url=BASE_URL, timeout=60, event_hooks=hooks) as c:
        _wait_until_ready(c)
        yield c


def _wait_until_ready(c):
    """Ready when signup, login, an account save and its statistics all work."""
    api = Api(c)
    deadline = time.time() + READY_TIMEOUT
    state = None
    while time.time() < deadline:
        try:
            if c.get("/accounts/demo").status_code == 200:
                user = api.new_user()
                user.save_account({"incomes": [], "expenses": [], "saving": saving(1)})
                points = user.statistics(until=bool)
                if points:
                    return
                state = "statistics not updated"
            else:
                state = "demo account not served"
        except (httpx.HTTPError, AssertionError) as e:
            state = repr(e)
        time.sleep(3)
    pytest.exit(f"system not ready: {state}", returncode=2)


@pytest.fixture
def api(client):
    return Api(client)


@pytest.fixture
def user(api):
    return api.new_user()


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
