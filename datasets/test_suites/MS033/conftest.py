import os
import time
import uuid

import httpx
import pytest

BASE_URL = os.environ.get("BASE_URL")
GATEWAY = (BASE_URL or "http://127.0.0.1:23018").rstrip("/")
OAUTH = os.environ.get("OAUTH_BASE_URL", BASE_URL or "http://127.0.0.1:23017").rstrip("/")
READY_TIMEOUT = float(os.environ.get("READY_TIMEOUT", "600"))
CLIENT = ("todo-app", "123456")

USERS = {
    "alex": ("apssouza22@gmail.com", "1234", 1, "Alex lindo"),
    "gaelle": ("gaelle@meama.com", "2222", 2, "Gaekke delicia"),
    "marcia": ("marciapalito@hotmail.com", "2222", 3, "Márcia almeida"),
}


def unique(prefix="todo"):
    return f"{prefix}-{uuid.uuid4().hex[:12]}"


class Api:
    def __init__(self, client):
        self.client = client

    def token_request(self, data, auth=CLIENT):
        return self.client.post(OAUTH + "/oauth/token", auth=auth, data=data)

    def login(self, name, **extra):
        email, password = USERS[name][:2]
        return self.token_request({"grant_type": "password", "username": email, "password": password, **extra})

    def token(self, name):
        r = self.login(name)
        assert r.status_code == 200, f"token: {r.status_code}"
        return r.json()["access_token"]

    def request(self, method, path, token=None, headers=None, **kw):
        headers = dict(headers or {})
        if token:
            headers["Authorization"] = "Bearer " + token
        return self.client.request(method, GATEWAY + path, headers=headers, **kw)

    def get(self, path, token):
        r = self.request("GET", path, token)
        assert r.status_code == 200, f"GET {path}: {r.status_code}"
        return r.json()

    def create(self, token, **body):
        return self.request("POST", "/accounts/me/todos", token, json=body)

    def todos(self, token):
        return self.get("/accounts/me/todos", token)

    def find(self, token, caption):
        found = [t for t in self.todos(token) if t["caption"] == caption]
        assert len(found) == 1, f"{len(found)} todos with the caption"
        return found[0]


@pytest.fixture(scope="session")
def client():
    with httpx.Client(timeout=30) as c:
        api = Api(c)
        deadline = time.time() + READY_TIMEOUT
        while True:
            try:
                token = api.token("alex")
                me = api.get("/accounts/me", token)
                caption = unique("ready")
                created = api.create(token, caption=caption, userEmail=USERS["alex"][0])
                if me["id"] == 1 and created.status_code == 200 and api.find(token, caption):
                    break
                state = f"create {created.status_code}"
            except (httpx.HTTPError, AssertionError, KeyError, ValueError) as e:
                state = repr(e)
            if time.time() > deadline:
                pytest.exit(f"system not ready: {state}", returncode=2)
            time.sleep(3)
        yield c


@pytest.fixture
def api(client):
    return Api(client)


@pytest.fixture(params=sorted(USERS))
def each_user(request):
    return request.param


@pytest.fixture
def alex(api):
    return api.token("alex")


@pytest.fixture
def gaelle(api):
    return api.token("gaelle")


def pytest_collection_modifyitems(config, items):
    if os.environ.get("REVERSE_ORDER") == "1":
        items.reverse()
