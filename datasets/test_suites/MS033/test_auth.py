import base64
import json

import pytest

from conftest import USERS


def claims(token):
    part = token.split(".")[1]
    return json.loads(base64.urlsafe_b64decode(part + "=" * (-len(part) % 4)))


def test_password_grant(api, each_user):
    r = api.login(each_user)
    assert r.status_code == 200
    body = r.json()
    assert body["token_type"] == "bearer" and body["scope"] == "write"
    assert body["refresh_token"] and body["jti"]
    assert 40000 < body["expires_in"] <= 43200
    c = claims(body["access_token"])
    assert c["user_name"] == USERS[each_user][0]
    assert c["client_id"] == "todo-app"
    assert c["aud"] == ["todo"]
    assert sorted(c["authorities"]) == ["USER", "write"]


def test_refresh_grant(api):
    refresh = api.login("alex").json()["refresh_token"]
    r = api.token_request({"grant_type": "refresh_token", "refresh_token": refresh})
    assert r.status_code == 200
    assert api.get("/accounts/me", r.json()["access_token"])["id"] == 1


def test_wrong_password(api):
    r = api.token_request({"grant_type": "password", "username": USERS["alex"][0], "password": "no"})
    assert r.status_code == 400
    assert r.json() == {"error": "invalid_grant", "error_description": "Bad credentials"}


@pytest.mark.quirk
def test_unknown_user(api):
    r = api.token_request({"grant_type": "password", "username": "nobody@example.com", "password": "x"})
    assert r.status_code == 401
    assert r.json()["error_description"] == "Cannot pass null or empty values to constructor"


def test_wrong_client_secret(api):
    r = api.token_request({"grant_type": "password", "username": "a", "password": "b"}, auth=("todo-app", "no"))
    assert r.status_code == 401
    assert r.json()["message"] == "Bad credentials"


def test_invalid_scope(api):
    r = api.login("alex", scope="read")
    assert r.status_code == 400
    assert r.json()["error"] == "invalid_scope"


def test_disallowed_grant(api):
    r = api.token_request({"grant_type": "client_credentials"})
    assert r.status_code == 401
    assert r.json()["error"] == "invalid_client"


@pytest.mark.parametrize("path", ["/accounts", "/accounts/me", "/accounts/me/todos", "/todos", "/nope"])
def test_requires_token(api, path):
    r = api.request("GET", path)
    assert r.status_code == 401
    assert r.json()["error"] == "unauthorized"


def test_garbage_token(api):
    r = api.request("GET", "/accounts", "abc")
    assert r.status_code == 401
    assert r.json()["error"] == "invalid_token"


def test_tampered_token(api, alex):
    head, body, sig = alex.split(".")
    forged = ".".join([head, body, sig[:-6] + ("AAAAAA" if not sig.endswith("AAAAAA") else "BBBBBB")])
    assert api.request("GET", "/accounts", forged).status_code == 401
