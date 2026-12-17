import pytest

from conftest import BROWSER, PASSWORD, saving, unique_name

NEW_ACCOUNT = {"incomes": None, "expenses": None, "note": None,
               "saving": {"amount": 0, "currency": "USD", "interest": 0, "deposit": False, "capitalization": False}}


def test_signup_returns_new_account(api):
    name = unique_name()
    r = api.signup(name)
    assert r.status_code == 200
    body = r.json()
    assert set(body) == {"name", "lastSeen", *NEW_ACCOUNT}
    assert body["name"] == name
    assert {k: body[k] for k in NEW_ACCOUNT} == NEW_ACCOUNT
    assert body["lastSeen"]


def test_signed_up_user_can_log_in(api):
    name = unique_name()
    api.signup(name)
    r = api.token(name)
    assert r.status_code == 200
    token = r.json()
    assert token["token_type"] == "bearer"
    assert token["scope"] == "ui"
    assert token["access_token"] and token["refresh_token"]
    assert 0 < token["expires_in"] <= 43200


def test_duplicate_signup_is_rejected(api):
    name = unique_name()
    assert api.signup(name).status_code == 200
    assert api.signup(name, "another1").status_code == 400
    # The first password still works, the second does not.
    assert api.token(name).status_code == 200
    assert api.token(name, "another1").status_code == 400


def test_demo_name_is_taken(api):
    assert api.signup("demo").status_code == 400


def test_usernames_are_case_sensitive(api):
    name = unique_name()
    assert api.signup(name.upper()).status_code == 200
    assert api.signup(name).status_code == 200
    assert api.token(name.upper()).status_code == 200
    assert api.token(name).status_code == 200


@pytest.mark.parametrize("length", [3, 20])
def test_username_length_limits_are_inclusive(api, length):
    # Short random names can collide with earlier runs, so allow a few tries.
    codes = []
    for _ in range(5):
        codes.append(api.signup(unique_name(length)).status_code)
        if codes[-1] == 200:
            break
    assert codes[-1] == 200, codes


@pytest.mark.parametrize("length", [2, 21])
def test_username_outside_limits_is_rejected(api, length):
    name = unique_name(length)
    assert api.signup(name).status_code == 400
    assert api.token(name).status_code == 400


@pytest.mark.parametrize("password", ["x" * 6, "x" * 40])
def test_password_length_limits_are_inclusive(api, password):
    name = unique_name()
    assert api.signup(name, password).status_code == 200
    assert api.token(name, password).status_code == 200


@pytest.mark.parametrize("password", ["x" * 5, "x" * 41])
def test_password_outside_limits_is_rejected(api, password):
    name = unique_name()
    assert api.signup(name, password).status_code == 400
    assert api.signup(name).status_code == 200


@pytest.mark.parametrize("body", [{}, {"username": None, "password": PASSWORD}, {"password": PASSWORD},
                                  {"username": "pmmissingpass"}])
def test_signup_with_missing_fields_is_rejected(client, body):
    assert client.post("/accounts/", json=body).status_code == 400


@pytest.mark.parametrize("content", [b"", b"{bad", b"[]"])
def test_signup_with_unreadable_body_is_rejected(client, content):
    r = client.post("/accounts/", content=content, headers={"Content-Type": "application/json"})
    assert r.status_code == 400


def test_wrong_password_is_rejected(api):
    name = unique_name()
    api.signup(name)
    r = api.token(name, "wrong-password")
    assert r.status_code == 400
    assert r.json()["error"] == "invalid_grant"


def test_unknown_user_cannot_log_in(api):
    r = api.token(unique_name())
    assert r.status_code == 400
    assert r.json()["error"] == "invalid_grant"


def test_login_needs_the_client_credentials(api, client):
    name = unique_name()
    api.signup(name)
    data = {"grant_type": "password", "username": name, "password": PASSWORD, "scope": "ui"}
    assert client.post("/uaa/oauth/token", data=data).status_code == 401
    bad_client = {"Authorization": "Basic dW5rbm93bjo="}  # "unknown:"
    assert client.post("/uaa/oauth/token", data=data, headers=bad_client).status_code == 401


def test_browser_client_cannot_use_client_credentials(client):
    r = client.post("/uaa/oauth/token", data={"grant_type": "client_credentials", "scope": "ui"}, headers=BROWSER)
    assert r.status_code == 401
    assert r.json()["error"] == "invalid_client"


def test_scope_defaults_to_ui(api, client):
    name = unique_name()
    api.signup(name)
    r = client.post("/uaa/oauth/token", headers=BROWSER,
                    data={"grant_type": "password", "username": name, "password": PASSWORD})
    assert r.status_code == 200
    assert r.json()["scope"] == "ui"


def test_server_scope_is_refused(api):
    name = unique_name()
    api.signup(name)
    r = api.token(name, scope="server")
    assert r.status_code == 400
    assert r.json()["error"] == "invalid_scope"


@pytest.mark.quirk
def test_logging_in_again_returns_the_same_token(api):
    name = unique_name()
    api.signup(name)
    first, second = api.token(name).json(), api.token(name).json()
    assert second["access_token"] == first["access_token"]
    assert second["refresh_token"] == first["refresh_token"]


def test_refresh_issues_a_new_token_and_revokes_the_old_one(api, user):
    old = user.token["access_token"]
    r = api.refresh(user.token["refresh_token"])
    assert r.status_code == 200
    new = r.json()
    assert new["access_token"] != old
    assert new["scope"] == "ui"
    assert user.get("/accounts/current").status_code == 401
    r = api.c.get("/accounts/current", headers={"Authorization": f"Bearer {new['access_token']}"})
    assert r.status_code == 200
    assert r.json()["name"] == user.name


def test_unknown_refresh_token_is_rejected(api):
    assert api.refresh("not-a-token").status_code in (400, 401)


@pytest.mark.parametrize("path", ["/accounts/current", "/statistics/current", "/notifications/recipients/current",
                                  "/uaa/users/current"])
def test_protected_reads_need_a_token(client, path):
    assert client.get(path).status_code == 401
    assert client.get(path, headers={"Authorization": "Bearer not-a-token"}).status_code == 401


@pytest.mark.parametrize("path", ["/accounts/current", "/notifications/recipients/current"])
def test_protected_writes_need_a_token(client, path):
    assert client.put(path, json={}).status_code == 401


def test_current_user_is_identified_by_token(user):
    body = user.ok("/uaa/users/current")
    assert body["name"] == user.name
    assert body["authenticated"] is True


def test_users_cannot_create_login_users_directly(api, user):
    name = unique_name()
    r = user.post("/uaa/users", json={"username": name, "password": PASSWORD})
    assert r.status_code in (403, 404, 405)
    assert api.token(name).status_code == 400


def test_users_cannot_write_statistics_directly(user):
    body = {"incomes": [], "expenses": [], "saving": saving(1000)}
    r = user.put(f"/statistics/{user.name}", json=body)
    assert r.status_code in (403, 404, 405)
    assert user.ok("/statistics/current") == []
