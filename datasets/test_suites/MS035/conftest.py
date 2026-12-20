import os
import random
import time
import uuid

import httpx
import pytest

BASE_URL = os.environ.get("BASE_URL")
GATEWAY = (BASE_URL or "http://127.0.0.1:25000").rstrip("/")
AUTH = os.environ.get("AUTH_BASE_URL", BASE_URL or "http://127.0.0.1:25999").rstrip("/") + "/uaa"
READY_TIMEOUT = float(os.environ.get("READY_TIMEOUT", "600"))
CLIENT = ("acme", "acmesecret")
BLOG_CMD = "/command/blog/blogpostcommands"
BLOG = "/query/blog/blogposts"
PROJECT_CMD = "/command/project/projectcommands"
PROJECT = "/query/project/projects"


def unique(prefix="t"):
    return f"{prefix}-{uuid.uuid4().hex[:12]}"


def wait_for(fn, what, timeout=20):
    end = time.time() + timeout
    while True:
        value = fn()
        if value:
            return value
        if time.time() > end:
            raise AssertionError(f"timed out waiting for {what}")
        time.sleep(0.25)


def rid(resource):
    return resource["_links"]["self"]["href"].rsplit("/", 1)[-1]


class Api:
    def __init__(self, c):
        self.c = c

    def get(self, path, **kw):
        return self.c.get(GATEWAY + path, **kw)

    def post(self, path, **kw):
        return self.c.post(GATEWAY + path, **kw)

    def request(self, method, path, **kw):
        return self.c.request(method, GATEWAY + path, **kw)

    def token(self, data, auth=CLIENT):
        return self.c.post(AUTH + "/oauth/token", auth=auth, data=data)

    def blog_body(self, **over):
        body = {"title": unique("title"), "rawContent": "raw text", "publicSlug": unique("slug"),
                "draft": True, "broadcast": False, "category": "ENGINEERING",
                "publishAt": f"{random.randint(2100, 9000)}-03-04T10:00:00+00:00"}
        body.update(over)
        return body

    def find_blog(self, title):
        r = self.get(BLOG + "/search/findByTitle", params={"title": title})
        return r.json() if r.status_code == 200 else None

    def new_blog(self, **over):
        body = self.blog_body(**over)
        r = self.post(BLOG_CMD, json=body)
        assert r.status_code == 201, f"create blog: {r.status_code}"
        return body, wait_for(lambda: self.find_blog(body["title"]), "blog post")

    def projects(self, **params):
        r = self.get(PROJECT, params={"size": 2000, **params})
        assert r.status_code == 200, f"list projects: {r.status_code}"
        return r.json()

    def find_project(self, name):
        found = [p for p in self.projects()["_embedded"]["projects"] if p["name"] == name]
        return found[0] if found else None

    def new_project(self, **over):
        body = {"name": unique("project"), "repoUrl": "http://repo", "siteUrl": "http://site",
                "category": "tooling", "description": "text"}
        body.update(over)
        r = self.post(PROJECT_CMD, json=body)
        assert r.status_code == 201, f"create project: {r.status_code}"
        return body, wait_for(lambda: self.find_project(body["name"]), "project")


@pytest.fixture(scope="session")
def client():
    with httpx.Client(timeout=30) as c:
        api = Api(c)
        deadline = time.time() + READY_TIMEOUT
        while True:
            try:
                api.new_blog()
                api.new_project()
                if api.token({"grant_type": "client_credentials"}).status_code == 200:
                    break
                state = "token"
            except (httpx.HTTPError, AssertionError, KeyError, ValueError) as e:
                state = repr(e)
            if time.time() > deadline:
                pytest.exit(f"system not ready: {state}", returncode=2)
            time.sleep(3)
        yield c


@pytest.fixture
def api(client):
    return Api(client)


def pytest_collection_modifyitems(config, items):
    if os.environ.get("REVERSE_ORDER") == "1":
        items.reverse()
