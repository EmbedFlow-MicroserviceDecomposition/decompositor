import pytest

from conftest import USERS, unique

ALEX, GAELLE = USERS["alex"][0], USERS["gaelle"][0]


def test_accounts(api, alex):
    accounts = api.get("/accounts", alex)
    assert [(a["id"], a["name"], a["email"]) for a in accounts] == [(i, n, e) for e, _, i, n in USERS.values()]
    assert all(set(a) == {"id", "authId", "name", "email"} and a["authId"] == 0 for a in accounts)


def test_me(api, each_user):
    email, _, uid, name = USERS[each_user]
    assert api.get("/accounts/me", api.token(each_user)) == {"id": uid, "authId": 0, "name": name, "email": email}


def test_create_todo(api, alex):
    caption = unique()
    r = api.create(alex, caption=caption, userEmail=ALEX, description="d", priority=3)
    assert (r.status_code, r.content) == (200, b"")
    todo = api.find(alex, caption)
    assert set(todo) == {"id", "caption", "userEmail", "description", "priority"}
    assert (todo["userEmail"], todo["description"], todo["priority"]) == (ALEX, "d", 3)


def test_defaults(api, alex):
    caption = unique()
    api.create(alex, caption=caption, userEmail=ALEX)
    todo = api.find(alex, caption)
    assert (todo["description"], todo["priority"]) == (None, 0)


@pytest.mark.quirk
def test_owner_comes_from_body(api, alex, gaelle):
    caption = unique()
    assert api.create(alex, caption=caption, userEmail=GAELLE).status_code == 200
    assert api.find(gaelle, caption)["userEmail"] == GAELLE
    assert not [t for t in api.todos(alex) if t["caption"] == caption]


@pytest.mark.parametrize("body", [
    {}, {"caption": "a", "userEmail": ALEX}, {"caption": "x" * 257, "userEmail": ALEX}, {"caption": "no owner"},
    {"caption": "urgent", "userEmail": ALEX, "priority": 11}])
def test_invalid_todo(api, alex, body):
    r = api.create(alex, **body)
    assert r.status_code == 500
    assert r.json()["message"] == "TodoClient#createTodo(Todo) failed and no fallback available."


@pytest.mark.parametrize("extra", [{"priority": 11, "description": "why"}, {"priority": 10}])
def test_priority_rule(api, alex, extra):
    caption = unique()
    assert api.create(alex, caption=caption, userEmail=ALEX, **extra).status_code == 200
    assert api.find(alex, caption)["priority"] == extra["priority"]


@pytest.mark.quirk
def test_create_with_existing_id_overwrites(api, alex, gaelle):
    first, second = unique(), unique()
    api.create(alex, caption=first, userEmail=ALEX)
    tid = api.find(alex, first)["id"]
    assert api.create(gaelle, id=tid, caption=second, userEmail=GAELLE).status_code == 200
    assert api.find(gaelle, second)["id"] == tid
    assert not [t for t in api.todos(alex) if t["id"] == tid]


@pytest.mark.quirk
def test_todos_listing_has_user_shape(api, alex):
    before = {u["id"] for u in api.get("/todos", alex)}
    caption = unique()
    api.create(alex, caption=caption, userEmail=ALEX)
    listing = api.get("/todos", alex)
    assert all(set(u) == {"id", "authId", "name", "email"} for u in listing)
    assert all((u["authId"], u["name"], u["email"]) == (0, None, None) for u in listing)
    assert api.find(alex, caption)["id"] in {u["id"] for u in listing} - before


@pytest.mark.parametrize("name,email,caption", [("marcia", "marcia@gmail.com", "Test caption 3")])
def test_seeded_todos_belong_to_other_addresses(api, name, email, caption):
    """The seeded todos of gael@ and marcia@ use addresses that match no account."""
    assert not [t for t in api.todos(api.token(name)) if t["caption"] == caption]


def test_malformed_json(api, alex):
    r = api.request("POST", "/accounts/me/todos", alex, content=b"{", headers={"Content-Type": "application/json"})
    assert r.status_code == 400
    assert r.json()["error"] == "Bad Request"


def test_wrong_content_type(api, alex):
    r = api.request("POST", "/accounts/me/todos", alex, content=b"x", headers={"Content-Type": "text/plain"})
    assert r.status_code == 415


@pytest.mark.parametrize("method,path,status", [("GET", "/nope", 404), ("DELETE", "/accounts", 405),
                                                ("PUT", "/accounts/me/todos", 405)])
def test_routing_errors(api, alex, method, path, status):
    r = api.request(method, path, alex)
    assert r.status_code == status
    assert (r.json()["status"], r.json()["path"]) == (status, path)
