import base64
import json

import pytest

from conftest import BLOG, BLOG_CMD, AUTH


def claims(token):
    part = token.split(".")[1]
    return json.loads(base64.urlsafe_b64decode(part + "=" * (-len(part) % 4)))


@pytest.mark.parametrize("user,role", [("idugalic", "ROLE_ADMIN"), ("odugalic", "ROLE_USER")])
def test_password_grant(api, user, role):
    r = api.token({"grant_type": "password", "username": user, "password": user, "scope": "openid"})
    assert r.status_code == 200
    body = r.json()
    assert body["token_type"] == "bearer" and body["scope"] == "openid" and body["refresh_token"]
    c = claims(body["access_token"])
    assert (c["user_name"], c["authorities"], c["client_id"], c["scope"]) == (user, [role], "acme", ["openid"])


def test_client_credentials(api):
    body = api.token({"grant_type": "client_credentials"}).json()
    assert len(body["scope"].split()) == 9
    assert claims(body["access_token"])["authorities"] == ["CLIENT"]


def test_bad_password(api):
    r = api.token({"grant_type": "password", "username": "idugalic", "password": "no"})
    assert r.status_code == 400 and r.json()["error"] == "invalid_grant"


def test_bad_client(api):
    r = api.token({"grant_type": "client_credentials"}, auth=("acme", "no"))
    assert r.status_code == 401
    assert r.json()["message"] == "Bad credentials"


def test_token_key(api):
    r = api.c.get(AUTH + "/oauth/token_key")
    assert r.status_code == 200
    assert r.json()["alg"] == "SHA256withRSA" and "BEGIN PUBLIC KEY" in r.json()["value"]


def test_check_token(api):
    token = api.token({"grant_type": "client_credentials"}).json()["access_token"]
    r = api.c.get(AUTH + "/oauth/check_token", params={"token": token}, auth=("acme", "acmesecret"))
    assert r.status_code == 200 and r.json()["client_id"] == "acme"


@pytest.mark.quirk
def test_gateway_rejects_valid_token(api):
    token = api.token({"grant_type": "password", "username": "idugalic", "password": "idugalic"}).json()["access_token"]
    for r in (api.get(BLOG, headers={"Authorization": "Bearer " + token}),
              api.post(BLOG_CMD, json=api.blog_body(), headers={"Authorization": "Bearer " + token})):
        assert r.status_code == 401 and r.json()["error"] == "invalid_token"


def test_gateway_rejects_junk_token(api):
    r = api.get(BLOG, headers={"Authorization": "Bearer junk"})
    assert r.status_code == 401
    assert r.json() == {"error": "invalid_token", "error_description": "Invalid access token: junk"}
