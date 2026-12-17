import os
import re
import secrets
import time
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

import httpx
import pytest

BASE_URL = os.environ.get("BASE_URL", "http://127.0.0.1:20118").rstrip("/")
READY_TIMEOUT = float(os.environ.get("READY_TIMEOUT", "600"))
# How long a change may take to reach the other parts of the system.
SETTLE_TIMEOUT = float(os.environ.get("SETTLE_TIMEOUT", "20"))
# How long an expired quote may take to be marked as expired.
EXPIRY_TIMEOUT = float(os.environ.get("EXPIRY_TIMEOUT", "150"))
# How long to wait before concluding that something did not change.
QUIET_PERIOD = float(os.environ.get("QUIET_PERIOD", "3"))

CSS = "/customer-self-service"
CM = "/customer-management"
PM = "/policy-management"

ADMIN = {"email": "admin@example.com", "password": "1password", "customerId": "rgpp0wkpec"}
SEED_POLICY = "fvo5pkqerr"

_NAME_RE = re.compile(r"(?<=/)[a-z0-9]{10}(?=/|$)")
_NUM_RE = re.compile(r"(?<=/)\d+(?=/|$)")


def unique(prefix="t"):
    return f"{prefix}{secrets.token_hex(5)}"


def iso(d):
    """A date or datetime as the system's JSON timestamp."""
    if isinstance(d, date) and not isinstance(d, datetime):
        d = datetime(d.year, d.month, d.day, tzinfo=timezone.utc)
    return d.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000+00:00")


def day(value):
    """The calendar day of a JSON date or timestamp."""
    return value[:10] if value else value


def money(amount, currency="CHF"):
    return {"amount": amount, "currency": currency}


def same_money(actual, expected):
    return actual is not None and Decimal(str(actual["amount"])) == Decimal(str(expected["amount"])) \
        and actual["currency"] == expected["currency"]


def years_ago(years, extra_days=100):
    today = date.today()
    try:
        then = today.replace(year=today.year - years)
    except ValueError:
        then = today.replace(year=today.year - years, day=28)
    return then - timedelta(days=extra_days)


def address(street=None, postal="8640", city="Rapperswil"):
    return {"streetAddress": street or f"{unique('Street ')} 1", "postalCode": postal, "city": city}


# The runner reports the last request of a failed test as METHOD + route, never values.
_last = {}


def _remember(request):
    path = _NUM_RE.sub("{id}", _NAME_RE.sub("{id}", request.url.path))
    _last["op"] = f"{request.method} {path}"


def _remember_response(response):
    _last["status"] = response.status_code


class Customer:
    """A self-service user with a registered customer profile."""

    def __init__(self, api, email, password, headers, profile):
        self.api, self.email, self.password, self.headers = api, email, password, headers
        self.profile = profile
        self.id = profile["customerId"]

    def get(self, path, **kw):
        return self.api.c.get(CSS + path, headers=self.headers, **kw)

    def post(self, path, **kw):
        return self.api.c.post(CSS + path, headers=self.headers, **kw)

    def put(self, path, **kw):
        return self.api.c.put(CSS + path, headers=self.headers, **kw)

    def patch(self, path, **kw):
        return self.api.c.patch(CSS + path, headers=self.headers, **kw)

    def info(self):
        a = {k: self.profile[k] for k in ("streetAddress", "postalCode", "city")}
        return {"customerId": self.id, "firstname": self.profile["firstname"], "lastname": self.profile["lastname"],
                "contactAddress": a, "billingAddress": a}

    def request_quote(self, insurance_type="Home Insurance", start=None, deductible=None):
        body = {"customerInfo": self.info(),
                "insuranceOptions": {"startDate": iso(start or date(2030, 1, 1)), "insuranceType": insurance_type,
                                     "deductible": deductible or money(1000)}}
        r = self.post("/insurance-quote-requests", json=body)
        assert r.status_code == 200, f"quote request: {r.status_code}"
        return r.json()

    def quote(self, qid):
        r = self.get(f"/insurance-quote-requests/{qid}")
        assert r.status_code == 200, f"quote: {r.status_code}"
        return r.json()

    def decide(self, qid, status):
        return self.patch(f"/insurance-quote-requests/{qid}", json={"status": status})


class Api:
    def __init__(self, client):
        self.c = client

    # self-service accounts
    def signup(self, email=None, password="pw-secret1"):
        email = email or f"{unique()}@example.com"
        return email, password, self.c.post(f"{CSS}/auth/signup", json={"email": email, "password": password})

    def login(self, email, password):
        return self.c.post(f"{CSS}/auth", json={"email": email, "password": password})

    def token_headers(self, email, password):
        r = self.login(email, password)
        assert r.status_code == 200, f"login: {r.status_code}"
        return {"X-Auth-Token": r.json()["token"]}

    def registration(self, **fields):
        body = {"firstname": unique("First"), "lastname": unique("Last"), "birthday": iso(date(1985, 5, 20)),
                "city": "Rapperswil", "streetAddress": f"{unique('Street ')} 7", "postalCode": "8640",
                "phoneNumber": "055 222 4111"}
        body.update(fields)
        return body

    def new_user(self):
        email, password, r = self.signup()
        assert r.status_code == 200, f"signup: {r.status_code}"
        return email, password, self.token_headers(email, password)

    def customer(self, **fields):
        email, password, headers = self.new_user()
        r = self.c.post(f"{CSS}/customers", json=self.registration(**fields), headers=headers)
        assert r.status_code == 200, f"register customer: {r.status_code}"
        return Customer(self, email, password, headers, r.json())

    # policy management (staff)
    def pm_quote(self, qid):
        r = self.c.get(f"{PM}/insurance-quote-requests/{qid}")
        assert r.status_code == 200, f"pm quote: {r.status_code}"
        return r.json()

    def respond(self, qid, status="QUOTE_RECEIVED", expires=None, premium=None, limit=None):
        body = {"status": status}
        if status == "QUOTE_RECEIVED":
            body.update({"expirationDate": iso(expires or date(2031, 1, 1)),
                         "insurancePremium": premium or money(250), "policyLimit": limit or money(100000)})
        return self.c.patch(f"{PM}/insurance-quote-requests/{qid}", json=body)

    def policy_body(self, customer_id, **fields):
        body = {"customerId": customer_id,
                "policyPeriod": {"startDate": iso(date(2030, 1, 1)), "endDate": iso(date(2031, 1, 1))},
                "policyType": "Car Insurance", "deductible": money(500), "policyLimit": money(20000),
                "insurancePremium": money("99.5"),
                "insuringAgreement": {"agreementItems": [{"title": "Glass", "description": "Windows and mirrors"}]}}
        body.update(fields)
        return body

    def create_policy(self, customer_id, **fields):
        r = self.c.post(f"{PM}/policies", json=self.policy_body(customer_id, **fields))
        assert r.status_code == 200, f"create policy: {r.status_code}"
        return r.json()


def statuses(quote):
    return [s["status"] for s in quote["statusHistory"]]


def settle(read, done, timeout=None):
    """Poll read() until done(value); return the last value."""
    deadline = time.time() + (SETTLE_TIMEOUT if timeout is None else timeout)
    while True:
        value = read()
        if done(value) or time.time() > deadline:
            return value
        time.sleep(0.5)


def quietly(read):
    time.sleep(QUIET_PERIOD)
    return read()


@pytest.fixture(scope="session")
def client():
    hooks = {"request": [_remember], "response": [_remember_response]}
    with httpx.Client(base_url=BASE_URL, timeout=60, event_hooks=hooks) as c:
        _wait_until_ready(c)
        yield c


def _wait_until_ready(c):
    """Ready when staff views answer and a customer can log in and register."""
    api = Api(c)
    deadline = time.time() + READY_TIMEOUT
    state = None
    while time.time() < deadline:
        try:
            codes = (c.get(f"{CM}/customers").status_code, c.get(f"{PM}/customers").status_code,
                     api.login(ADMIN["email"], ADMIN["password"]).status_code)
            if codes == (200, 200, 200):
                customer = api.customer()
                q = customer.request_quote()
                seen = settle(lambda: c.get(f"{PM}/insurance-quote-requests/{q['id']}").status_code, lambda s: s == 200)
                if seen == 200:
                    return
                state = "quote request not visible to staff"
            else:
                state = codes
        except (httpx.HTTPError, AssertionError, KeyError, ValueError) as e:
            state = repr(e)[:120]
        time.sleep(3)
    pytest.exit(f"system not ready: {state}", returncode=2)


@pytest.fixture
def api(client):
    return Api(client)


@pytest.fixture
def customer(api):
    return api.customer()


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
