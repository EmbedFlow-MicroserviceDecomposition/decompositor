import os
import re
import secrets
import time

import httpx
import pytest

BASE_URL = os.environ.get("BASE_URL", "http://127.0.0.1:20320").rstrip("/")
READY_TIMEOUT = float(os.environ.get("READY_TIMEOUT", "600"))
# How long friendship changes may take to show up in recommendations.
SETTLE_TIMEOUT = float(os.environ.get("SETTLE_TIMEOUT", "30"))
# How long to wait before concluding that something did not change.
QUIET_PERIOD = float(os.environ.get("QUIET_PERIOD", "3"))
# Pause between creating users and befriending them, so derived views know the users.
USER_SETTLE = float(os.environ.get("USER_SETTLE", "2"))

USERS = "/user/v1/users"
USER_FIELDS = {"id", "firstName", "lastName", "createdAt", "lastModified"}
FRIEND_FIELDS = {"id", "userId", "friendId", "createdAt", "updatedAt"}

_ID_RE = re.compile(r"/\d+(?=/|$)")


def name(prefix="n"):
    return f"{prefix}-{secrets.token_hex(5)}"


# The runner reports the last request of a failed test as METHOD + route, never values.
_last = {}


def _remember(request):
    _last["op"] = f"{request.method} {_ID_RE.sub('/{id}', request.url.path)}"


def _remember_response(response):
    _last["status"] = response.status_code


class Api:
    def __init__(self, client):
        self.c = client

    # users
    def create_user(self, first=None, last=None):
        return self.c.post(USERS, json={"firstName": name("first") if first is None else first,
                                        "lastName": name("last") if last is None else last})

    def user(self, first=None, last=None):
        r = self.create_user(first, last)
        assert r.status_code == 201, f"create user: {r.status_code}"
        return r.json()

    def users(self, n):
        """n new users, given time to reach derived views."""
        made = [self.user() for _ in range(n)]
        time.sleep(USER_SETTLE)
        return made

    def get_user(self, uid):
        return self.c.get(f"{USERS}/{uid}")

    def update_user(self, uid, body):
        return self.c.put(f"{USERS}/{uid}", json=body)

    # friendships
    def add_friend(self, uid, fid):
        return self.c.post(f"/friend/v1/users/{uid}/commands/addFriend", params={"friendId": fid})

    def befriend(self, a, b):
        r = self.add_friend(a["id"], b["id"])
        assert r.status_code == 201, f"add friend: {r.status_code}"
        return r.json()

    def remove_friend(self, uid, fid):
        return self.c.post(f"/friend/v1/users/{uid}/commands/removeFriend", params={"friendId": fid})

    def friends(self, uid):
        r = self.c.get(f"/friend/v1/users/{uid}/friends")
        assert r.status_code == 200, f"friends: {r.status_code}"
        return r.json()

    def friendship(self, friendship_id):
        return self.c.get(f"/friend/v1/friends/{friendship_id}")

    # recommendations
    def recommend(self, uid):
        return self.c.get(f"/recommendation/v1/users/{uid}/commands/recommendFriends")

    def mutual(self, uid, fid):
        return self.c.get(f"/recommendation/v1/users/{uid}/commands/findMutualFriends", params={"friendId": fid})

    def ranked(self, user, expected):
        """Recommendations for user as {user id: weight}, waiting until they equal expected."""
        return _settle(lambda: _ok(self.recommend(user["id"]), _ranked), expected)

    def mutual_ids(self, a, b, expected):
        return _settle(lambda: _ok(self.mutual(a["id"], b["id"]), lambda body: {u["id"] for u in body}), expected)


def _ok(r, convert):
    assert r.status_code == 200, f"{r.request.method} {r.request.url.path}: {r.status_code}"
    return convert(r.json())


def _ranked(body):
    return {entry["user"]["id"]: entry["weight"] for entry in body}


def _settle(read, expected):
    """Poll a derived view until it equals expected; then return what was last seen."""
    deadline = time.time() + SETTLE_TIMEOUT
    while True:
        seen = read()
        if seen == expected or time.time() > deadline:
            return seen
        time.sleep(0.5)


def quietly(read):
    """Read a derived view after giving it time to (wrongly) change."""
    time.sleep(QUIET_PERIOD)
    return read()


@pytest.fixture(scope="session")
def client():
    hooks = {"request": [_remember], "response": [_remember_response]}
    with httpx.Client(base_url=BASE_URL, timeout=60, event_hooks=hooks) as c:
        _wait_until_ready(c)
        yield c


def _wait_until_ready(c):
    """Ready when users, friendships and recommendations all work end to end."""
    api = Api(c)
    deadline = time.time() + READY_TIMEOUT
    state = None
    while time.time() < deadline:
        try:
            a, b, d = api.users(3)
            api.befriend(a, b)
            api.befriend(b, d)
            if api.ranked(a, {d["id"]: 1}) == {d["id"]: 1}:
                return
            state = "recommendations not updated"
        except (httpx.HTTPError, AssertionError, KeyError, ValueError) as e:
            state = repr(e)
        time.sleep(3)
    pytest.exit(f"system not ready: {state}", returncode=2)


@pytest.fixture
def api(client):
    return Api(client)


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
