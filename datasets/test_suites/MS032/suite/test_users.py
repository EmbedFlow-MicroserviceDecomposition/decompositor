import pytest

from conftest import USER_FIELDS, USERS, name


def test_create_returns_user(api):
    first, last = name("Ada"), name("Lovelace")
    r = api.create_user(first, last)
    assert r.status_code == 201
    user = r.json()
    assert set(user) == USER_FIELDS
    assert (user["firstName"], user["lastName"]) == (first, last)
    assert isinstance(user["id"], int)
    assert user["createdAt"] and user["lastModified"]


def test_created_user_can_be_read(api):
    user = api.user()
    r = api.get_user(user["id"])
    assert r.status_code == 200
    assert r.json() == user


def test_each_user_gets_its_own_id(api):
    a, b = api.user(), api.user()
    assert a["id"] != b["id"]


def test_same_names_make_separate_users(api):
    first, last = name(), name()
    a, b = api.user(first, last), api.user(first, last)
    assert a["id"] != b["id"]
    assert api.get_user(a["id"]).json()["firstName"] == api.get_user(b["id"]).json()["firstName"] == first


@pytest.mark.parametrize("first,last", [("", ""), ("Zoë", "Ñúñez 李"), ("x" * 500, "y"), ("O'Brien", "a\"b")])
def test_names_are_kept_as_sent(api, first, last):
    user = api.user(first, last)
    assert (user["firstName"], user["lastName"]) == (first, last)
    got = api.get_user(user["id"]).json()
    assert (got["firstName"], got["lastName"]) == (first, last)


def test_unknown_fields_are_ignored(api, client):
    r = client.post(USERS, json={"firstName": "A", "lastName": "B", "nickname": "c"})
    assert r.status_code == 201
    assert set(r.json()) == USER_FIELDS


@pytest.mark.quirk
@pytest.mark.parametrize("body", [{}, {"firstName": "A"}, {"lastName": "B"}, {"firstName": None, "lastName": "B"}])
def test_missing_names_are_a_server_error(client, body):
    assert client.post(USERS, json=body).status_code == 500


@pytest.mark.quirk
def test_client_supplied_id_is_a_server_error(api, client):
    existing = api.user()
    r = client.post(USERS, json={"id": existing["id"], "firstName": "X", "lastName": "Y"})
    assert r.status_code == 500
    assert api.get_user(existing["id"]).json() == existing


@pytest.mark.parametrize("content", [b"", b"{bad", b"[]", b"\"text\"", b"null"])
def test_unreadable_body_is_rejected(api, client, content):
    headers = {"Content-Type": "application/json"}
    assert client.post(USERS, content=content, headers=headers).status_code == 400
    user = api.user()
    assert client.put(f"{USERS}/{user['id']}", content=content, headers=headers).status_code == 400
    assert api.get_user(user["id"]).json() == user


def test_non_json_body_is_rejected(client):
    assert client.post(USERS, data={"firstName": "A", "lastName": "B"}).status_code == 415


@pytest.mark.quirk
@pytest.mark.parametrize("uid", [0, -1, 999_999_999])
def test_unknown_user_is_a_server_error(api, uid):
    assert api.get_user(uid).status_code == 500


@pytest.mark.parametrize("uid", ["abc", "1.5"])
def test_non_integer_user_id_is_rejected(api, uid):
    assert api.get_user(uid).status_code == 400


def test_update_changes_names(api):
    user = api.user()
    r = api.update_user(user["id"], {"id": user["id"], "firstName": "New", "lastName": "Name"})
    assert r.status_code == 200
    body = r.json()
    assert (body["id"], body["firstName"], body["lastName"]) == (user["id"], "New", "Name")
    got = api.get_user(user["id"]).json()
    assert (got["firstName"], got["lastName"]) == ("New", "Name")
    assert got["createdAt"] == user["createdAt"]


def test_update_ignores_timestamps_in_body(api):
    user = api.user()
    body = {"id": user["id"], "firstName": "T", "lastName": "S", "createdAt": "2000-01-01T00:00:00.000+00:00"}
    assert api.update_user(user["id"], body).status_code == 200
    assert api.get_user(user["id"]).json()["createdAt"] == user["createdAt"]


def test_update_touches_only_that_user(api):
    a, b = api.user(), api.user()
    api.update_user(a["id"], {"id": a["id"], "firstName": "Only", "lastName": "Me"})
    assert api.get_user(b["id"]).json() == b


@pytest.mark.quirk
def test_update_with_mismatched_id_is_a_server_error(api):
    a, b = api.user(), api.user()
    assert api.update_user(a["id"], {"id": b["id"], "firstName": "X", "lastName": "Y"}).status_code == 500
    assert api.get_user(a["id"]).json() == a
    assert api.get_user(b["id"]).json() == b


@pytest.mark.quirk
def test_update_without_id_is_a_server_error(api):
    a = api.user()
    assert api.update_user(a["id"], {"firstName": "X", "lastName": "Y"}).status_code == 500
    assert api.get_user(a["id"]).json() == a


@pytest.mark.quirk
def test_update_with_missing_name_is_a_server_error(api):
    a = api.user()
    assert api.update_user(a["id"], {"id": a["id"], "firstName": "X"}).status_code == 500
    assert api.get_user(a["id"]).json() == a


@pytest.mark.quirk
def test_update_of_unknown_user_is_a_server_error(api):
    assert api.update_user(999_999_999, {"id": 999_999_999, "firstName": "X", "lastName": "Y"}).status_code == 500
    assert api.get_user(999_999_999).status_code == 500
