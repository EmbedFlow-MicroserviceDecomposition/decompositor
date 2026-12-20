import os
import time
import uuid

import httpx
import pytest

BASE_URL = os.environ.get("BASE_URL", "http://127.0.0.1:20060").rstrip("/")


def _url(var, prefix):
    return os.environ.get(var, f"{BASE_URL}/{prefix}").rstrip("/")


URLS = {
    "employee": _url("EMPLOYEE_BASE_URL", "employee"),
    "department": _url("DEPARTMENT_BASE_URL", "department"),
    "organization": _url("ORGANIZATION_BASE_URL", "organization"),
}
READY_TIMEOUT = float(os.environ.get("READY_TIMEOUT", "300"))


def unique(prefix="t"):
    return f"{prefix}-{uuid.uuid4().hex[:12]}"


def unused_ref():
    """A foreign key value that no other record uses."""
    return 1_000_000_000_000 + uuid.uuid4().int % 1_000_000_000_000


class Resource:
    def __init__(self, client, base):
        self.client = client
        self.base = base

    def request(self, method, path="/", **kw):
        return self.client.request(method, self.base + path, **kw)

    def get(self, path="/"):
        return self.request("GET", path)

    def ok(self, path="/"):
        r = self.get(path)
        assert r.status_code == 200, f"GET {path}: {r.status_code}"
        return r.json()

    def post(self, **kw):
        return self.request("POST", "/", **kw)

    def create(self, body):
        r = self.post(json=body)
        assert r.status_code == 200, f"POST: {r.status_code}"
        return r.json()


class Api:
    def __init__(self, client):
        self.employees = Resource(client, URLS["employee"])
        self.departments = Resource(client, URLS["department"])
        self.organizations = Resource(client, URLS["organization"])

    # There is no delete endpoint, so every record uses unique values.
    def new_employee(self, **fields):
        body = {"organizationId": unused_ref(), "departmentId": unused_ref(),
                "name": unique("emp"), "age": 30, "position": "Developer"}
        body.update(fields)
        return self.employees.create(body)

    def new_department(self, **fields):
        body = {"organizationId": unused_ref(), "name": unique("dep")}
        body.update(fields)
        return self.departments.create(body)

    def new_organization(self, **fields):
        body = {"name": unique("org"), "address": unique("addr")}
        body.update(fields)
        return self.organizations.create(body)


@pytest.fixture(scope="session")
def client():
    with httpx.Client(timeout=30) as c:
        deadline = time.time() + READY_TIMEOUT
        probes = [URLS["employee"] + "/", URLS["department"] + "/", URLS["organization"] + "/"]
        api = Api(c)
        while True:
            try:
                codes = [c.get(u).status_code for u in probes]
                if codes == [200, 200, 200]:
                    # Cross-service calls need service discovery to have settled.
                    org = api.organizations.ok()[0]["id"]
                    codes = [api.organizations.get(f"/{org}/{p}").status_code for p in
                             ("with-departments-and-employees", "with-employees", "with-departments")]
                    if codes == [200, 200, 200]:
                        break
            except httpx.HTTPError as e:
                codes = repr(e)
            if time.time() > deadline:
                pytest.exit(f"system not ready: {codes}", returncode=2)
            time.sleep(2)
        yield c


@pytest.fixture
def api(client):
    return Api(client)


def pytest_collection_modifyitems(config, items):
    if os.environ.get("RUN_DESTRUCTIVE") == "1":
        return
    skip = pytest.mark.skip(reason="destructive: set RUN_DESTRUCTIVE=1 and restart afterwards")
    for item in items:
        if "destructive" in item.keywords:
            item.add_marker(skip)
