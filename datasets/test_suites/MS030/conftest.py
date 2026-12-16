import os
import time
import uuid

import httpx
import pytest

BASE_URL = os.environ.get("BASE_URL", "http://localhost:18765").rstrip("/")
ACCOUNTS_URL = os.environ.get("ACCOUNT_BASE_URL", BASE_URL + "/api/accounts").rstrip("/")
CUSTOMERS_URL = os.environ.get("CUSTOMER_BASE_URL", BASE_URL + "/api/customers").rstrip("/")
READY_TIMEOUT = float(os.environ.get("READY_TIMEOUT", "180"))


def unique(prefix):
    return f"{prefix}{uuid.uuid4().hex[:12]}"


def unused_customer_id():
    return 100_000_000 + uuid.uuid4().int % 1_000_000_000


class Resource:
    def __init__(self, client, base):
        self.client = client
        self.base = base

    def request(self, method, path="", **kw):
        return self.client.request(method, self.base + path, **kw)

    def get(self, path="", **kw):
        return self.request("GET", path, **kw)

    def post(self, path="", **kw):
        return self.request("POST", path, **kw)

    def delete(self, path="", **kw):
        return self.request("DELETE", path, **kw)

    def list(self):
        r = self.get()
        assert r.status_code == 200
        return r.json()


class Api:
    """Creates records and removes them afterwards, newest first."""

    def __init__(self, client):
        self.accounts = Resource(client, ACCOUNTS_URL)
        self.customers = Resource(client, CUSTOMERS_URL)
        self._created = []

    def _create(self, resource, body):
        r = resource.post(json=body)
        assert r.status_code == 200, r.status_code
        record = r.json()
        self._created.append((resource, record))
        return record

    def new_account(self, **fields):
        body = {"customerId": unused_customer_id(), "number": unique("acc")}
        body.update(fields)
        return self._create(self.accounts, body)

    def new_customer(self, **fields):
        body = {"pesel": unique("pes"), "name": "Test Person", "type": "INDIVIDUAL"}
        body.update(fields)
        return self._create(self.customers, body)

    def create_raw(self, resource, body):
        return self._create(resource, body)

    def cleanup(self):
        problems = []
        for resource, record in reversed(self._created):
            key = "number" if resource is self.accounts else "pesel"
            wanted = (record["id"], record.get(key))
            # Ids can collide (see README), so repeat until this record is gone.
            for _ in range(5):
                listing = resource.get()
                if listing.status_code != 200:
                    problems.append(wanted)
                    break
                if not any((x["id"], x.get(key)) == wanted for x in listing.json()):
                    break
                if resource.delete(f"/{record['id']}").status_code != 200:
                    problems.append(wanted)
                    break
        self._created.clear()
        assert not problems, f"cleanup failed, restart the system: {problems}"


@pytest.fixture(scope="session")
def client():
    with httpx.Client(timeout=30) as c:
        deadline = time.time() + READY_TIMEOUT
        probes = [ACCOUNTS_URL, CUSTOMERS_URL, CUSTOMERS_URL + "/1"]
        while True:
            try:
                codes = [c.get(u).status_code for u in probes]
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
    a = Api(client)
    yield a
    a.cleanup()
