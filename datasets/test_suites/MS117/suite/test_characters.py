"""Hero and villain rosters: the same REST contract, with villain-specific level handling on create."""
import httpx
import pytest

from conftest import KINDS, SEED, unique

FIELDS = {"id", "name", "otherName", "level", "picture", "powers"}


@pytest.fixture(params=KINDS)
def kind(request):
    return request.param


def full(**over):
    body = {"name": unique("Char"), "otherName": "Alter Ego", "level": 42, "picture": "https://img.example/c.png",
            "powers": "Telepathy, Flight"}
    body.update(over)
    return body


# ---- hello and seed data ----

def test_hello(client, kind):
    r = client.get(f"/api/{kind}/hello")
    assert r.status_code == 200
    assert r.text == {"heroes": "Hello Hero Resource", "villains": "Hello Villain Resource"}[kind]
    assert r.headers["content-type"].startswith("text/plain")


def test_list_returns_json_array_of_characters(client, kind):
    r = client.get(f"/api/{kind}")
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("application/json")
    items = r.json()
    assert isinstance(items, list) and len(items) >= 100
    for item in items:
        assert {"id", "name", "level"} <= set(item) <= FIELDS
        assert isinstance(item["id"], int) and isinstance(item["level"], int) and item["name"]


@pytest.mark.parametrize("index", range(3))
def test_seed_characters_present(api, kind, index):
    name, level, other = SEED[kind][index]
    found = api.named(kind, name)
    assert len(found) == 1
    assert found[0]["level"] == level
    assert found[0]["picture"].startswith("https://")
    assert found[0]["powers"]
    if other is not None:
        assert found[0].get("otherName", "") == other


def test_seed_character_by_id(api, kind):
    name = SEED[kind][0][0]
    seed = api.named(kind, name)[0]
    assert api.get(f"/api/{kind}/{seed['id']}") == seed


def test_rosters_are_separate(api):
    assert api.named("villains", SEED["heroes"][0][0]) == []
    assert api.named("heroes", SEED["villains"][0][0]) == []


# ---- create ----

def test_create_returns_201_with_location(client, kind):
    body = full()
    r = client.post(f"/api/{kind}", json=body)
    assert r.status_code == 201
    assert r.content == b""
    path = httpx.URL(r.headers["location"]).path
    assert path.startswith(f"/api/{kind}/") and path.rsplit("/", 1)[1].isdigit()
    client.delete(path)


def test_created_character_is_readable(api, kind):
    body = full()
    path, _ = api.create(kind, **body)
    got = api.get(path)
    assert got["id"] == int(path.rsplit("/", 1)[1])
    for k in ("name", "otherName", "picture", "powers"):
        assert got[k] == body[k]


def test_create_minimal_omits_absent_fields(api, kind):
    path, body = api.create(kind, name=unique("Min"), level=8)
    got = api.get(path)
    assert set(got) == {"id", "name", "level"}
    assert got["name"] == body["name"]


def test_hero_level_stored_as_given(api):
    path, _ = api.create("heroes", level=77)
    assert api.get(path)["level"] == 77


@pytest.mark.parametrize("given,stored", [(1, 1), (2, 1), (3, 2), (5, 3), (10, 5), (101, 51), (1000, 500)])
def test_villain_level_halved_on_create(api, given, stored):
    path, _ = api.create("villains", level=given)
    assert api.get(path)["level"] == stored


def test_created_character_listed(api, kind):
    path, body = api.create(kind)
    items = api.get(f"/api/{kind}")
    assert any(x["name"] == body["name"] and x["id"] == int(path.rsplit("/", 1)[1]) for x in items)


@pytest.mark.parametrize("length", [3, 50])
def test_create_name_length_boundaries_accepted(api, kind, length):
    name = ("N" + unique("")[1:].replace(" ", "") * 10)[:length]
    path, _ = api.create(kind, name=name)
    assert api.get(path)["name"] == name


def test_create_level_one_accepted(api, kind):
    path, _ = api.create(kind, level=1)
    assert api.get(path)["level"] == 1


@pytest.mark.parametrize("bad", [
    {"name": "ab", "level": 5},
    {"name": "x" * 51, "level": 5},
    {"name": "", "level": 5},
    {"level": 5},
    {"name": "Valid Name"},
    {"name": "Valid Name", "level": -1},
], ids=["name-2", "name-51", "name-empty", "no-name", "no-level", "level-negative"])
def test_create_invalid_rejected_with_400(client, api, kind, bad):
    marker = unique("Bad")
    body = dict(bad)
    if body.get("name") == "Valid Name":
        body["name"] = marker
    r = client.post(f"/api/{kind}", json=body)
    assert r.status_code == 400
    assert api.named(kind, marker) == []


def test_create_malformed_json_rejected(client, kind):
    r = client.post(f"/api/{kind}", content=b"{not json", headers={"Content-Type": "application/json"})
    assert r.status_code == 400


def test_villain_level_zero_rejected_with_400(client, api):
    name = unique("Zero")
    r = client.post("/api/villains", json={"name": name, "level": 0})
    assert r.status_code == 400
    assert api.named("villains", name) == []


@pytest.mark.quirk
def test_hero_level_zero_is_a_server_error(client, api):
    name = unique("Zero")
    r = client.post("/api/heroes", json={"name": name, "level": 0})
    assert r.status_code == 500
    assert api.named("heroes", name) == []


@pytest.mark.quirk
def test_create_with_client_id_is_a_server_error(client, api, kind):
    name = unique("WithId")
    r = client.post(f"/api/{kind}", json={"id": 7, "name": name, "level": 5})
    assert r.status_code == 500
    assert api.named(kind, name) == []


# ---- read ----

@pytest.mark.parametrize("ident", ["987654321", "abc"])
def test_get_unknown_is_404(client, kind, ident):
    r = client.get(f"/api/{kind}/{ident}")
    assert r.status_code == 404
    assert r.content == b""


def test_name_filter_case_insensitive_substring(api, kind):
    token = unique("").strip()
    a, _ = api.create(kind, name=f"Alpha {token} One")
    b, _ = api.create(kind, name=f"beta{token.upper()}two")
    api.create(kind, name=unique("Other"))
    r = api.c.get(f"/api/{kind}", params={"name_filter": token.lower()})
    assert r.status_code == 200
    assert sorted(x["id"] for x in r.json()) == sorted(int(p.rsplit("/", 1)[1]) for p in (a, b))


def test_name_filter_no_match_is_empty(client, kind):
    r = client.get(f"/api/{kind}", params={"name_filter": unique("none").replace(" ", "")})
    assert r.status_code == 200
    assert r.json() == []


def test_name_filter_empty_returns_all(client, kind):
    everything = client.get(f"/api/{kind}").json()
    filtered = client.get(f"/api/{kind}", params={"name_filter": ""}).json()
    assert sorted(x["id"] for x in filtered) == sorted(x["id"] for x in everything)


def test_random_character(api, kind):
    r = api.c.get(f"/api/{kind}/random")
    assert r.status_code == 200
    got = r.json()
    assert {"id", "name", "level"} <= set(got) <= FIELDS
    assert api.get(f"/api/{kind}/{got['id']}") == got


def test_random_varies(client, kind):
    names = {client.get(f"/api/{kind}/random").json()["name"] for _ in range(15)}
    assert len(names) >= 3


# ---- full update ----

def test_put_replaces_all_fields(api, kind):
    path, _ = api.create(kind, **full())
    new = {"name": unique("Renamed"), "level": 7}
    r = api.c.put(path, json=new)
    assert r.status_code == 204
    assert r.content == b""
    got = api.get(path)
    assert got == {"id": int(path.rsplit("/", 1)[1]), "name": new["name"], "level": 7}


def test_put_level_not_halved(api):
    path, _ = api.create("villains", level=10)
    assert api.c.put(path, json={"name": unique("V"), "level": 9}).status_code == 204
    assert api.get(path)["level"] == 9


@pytest.mark.quirk
def test_put_body_id_overrides_path(api, kind):
    a, a_body = api.create(kind)
    b, _ = api.create(kind)
    name = unique("Via")
    r = api.c.put(a, json={"id": int(b.rsplit("/", 1)[1]), "name": name, "level": 9})
    assert r.status_code == 204
    assert api.get(a)["name"] == a_body["name"]
    assert api.get(b)["name"] == name and api.get(b)["level"] == 9


@pytest.mark.parametrize("bad", [{"name": "ab", "level": 3}, {"level": 3}, {"name": "Okay Name"},
                                 {"name": "Okay Name", "level": -2}],
                         ids=["name-2", "no-name", "no-level", "level-negative"])
def test_put_invalid_rejected(api, kind, bad):
    path, body = api.create(kind)
    r = api.c.put(path, json=bad)
    assert r.status_code == 400
    assert api.get(path)["name"] == body["name"]


def test_put_unknown_is_404(client, kind):
    r = client.put(f"/api/{kind}/987654321", json={"name": "Ghost Rider", "level": 7})
    assert r.status_code == 404


# ---- partial update ----

def test_patch_merges_fields(api, kind):
    body = full()
    path, _ = api.create(kind, **body)
    r = api.c.patch(path, json={"powers": "Invisibility"})
    assert r.status_code == 200
    got = r.json()
    assert got["powers"] == "Invisibility"
    assert got["name"] == body["name"] and got["otherName"] == body["otherName"]
    assert api.get(path) == got


@pytest.mark.quirk
def test_patch_body_id_overrides_path(api, kind):
    a, a_body = api.create(kind)
    b, _ = api.create(kind)
    name = unique("Via")
    r = api.c.patch(a, json={"id": int(b.rsplit("/", 1)[1]), "name": name})
    assert r.status_code == 200
    assert r.json()["id"] == int(b.rsplit("/", 1)[1]) and r.json()["name"] == name
    assert api.get(a)["name"] == a_body["name"]
    assert api.get(b)["name"] == name


def test_patch_level_not_halved(api):
    path, _ = api.create("villains", level=10)
    assert api.c.patch(path, json={"level": 9}).json()["level"] == 9


def test_patch_empty_body_changes_nothing(api, kind):
    path, _ = api.create(kind, **full())
    before = api.get(path)
    r = api.c.patch(path, json={})
    assert r.status_code == 200
    assert r.json() == before == api.get(path)


def test_patch_null_field_is_ignored(api, kind):
    path, body = api.create(kind, **full())
    r = api.c.patch(path, json={"name": None, "level": 12})
    assert r.status_code == 200
    assert r.json()["name"] == body["name"] and r.json()["level"] == 12


@pytest.mark.parametrize("bad", [{"name": "ab"}, {"level": 0}, {"level": -4}], ids=["name-2", "level-0", "level-neg"])
def test_patch_invalid_rejected(api, kind, bad):
    path, _ = api.create(kind, **full())
    before = api.get(path)
    r = api.c.patch(path, json=bad)
    assert r.status_code == 400
    assert api.get(path) == before


def test_patch_unknown_is_404(client, kind):
    r = client.patch(f"/api/{kind}/987654321", json={"name": "Ghost Rider"})
    assert r.status_code == 404


# ---- delete ----

def test_delete_removes_character(api, kind):
    path, body = api.create(kind)
    r = api.c.delete(path)
    assert r.status_code == 204
    assert api.c.get(path).status_code == 404
    assert api.named(kind, body["name"]) == []


def test_delete_is_idempotent(api, kind):
    path, _ = api.create(kind)
    assert api.c.delete(path).status_code == 204
    assert api.c.delete(path).status_code == 204


def test_delete_unknown_is_204(client, kind):
    assert client.delete(f"/api/{kind}/987654321").status_code == 204


def test_delete_leaves_other_roster_alone(api):
    name = unique("Twin")
    hero, _ = api.create("heroes", name=name)
    villain, _ = api.create("villains", name=name)
    assert api.c.delete(villain).status_code == 204
    assert len(api.named("heroes", name)) == 1
    assert api.get(hero)["name"] == name
