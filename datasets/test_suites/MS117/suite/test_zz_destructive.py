"""Whole-roster replace and delete. Each test restores the roster it changed (characters get new ids)."""
import pytest

from conftest import FALLBACK_HERO, FALLBACK_VILLAIN, unique

pytestmark = pytest.mark.destructive

KEEP = ("name", "otherName", "level", "picture", "powers")


@pytest.fixture
def restore(client):
    saved = {}

    def remember(kind):
        saved[kind] = [{k: c[k] for k in KEEP if k in c} for c in client.get(f"/api/{kind}").json()]

    yield remember
    for kind, roster in saved.items():
        assert client.put(f"/api/{kind}", json=roster).status_code == 201
        assert len(client.get(f"/api/{kind}").json()) == len(roster)


def pairs(items):
    return sorted((c["name"], c["level"]) for c in items)


def test_replace_all_villains(api, restore):
    restore("villains")
    new = [{"name": unique("Only"), "level": 10, "picture": "https://img.example/1.png", "powers": "One"},
           {"name": unique("Only"), "level": 11}]
    r = api.c.put("/api/villains", json=new)
    assert r.status_code == 201
    assert r.content == b""
    roster = api.get("/api/villains")
    assert pairs(roster) == pairs(new)
    assert api.get("/api/villains/random")["name"] in {c["name"] for c in new}
    assert api.get("/api/fights/randomfighters")["villain"]["name"] in {c["name"] for c in new}


def test_replace_all_heroes(api, restore):
    restore("heroes")
    new = [{"name": unique("Solo"), "level": 5}]
    assert api.c.put("/api/heroes", json=new).status_code == 201
    roster = api.get("/api/heroes")
    assert pairs(roster) == pairs(new)
    assert api.get(f"/api/heroes/{roster[0]['id']}")["name"] == new[0]["name"]


def test_replace_all_invalid_keeps_roster(api, restore):
    restore("villains")
    before = pairs(api.get("/api/villains"))
    assert api.c.put("/api/villains", json=[{"name": "ab", "level": 10}]).status_code == 400
    assert pairs(api.get("/api/villains")) == before


@pytest.mark.quirk
def test_replace_all_with_ids_is_server_error(api, restore):
    restore("heroes")
    before = pairs(api.get("/api/heroes"))
    r = api.c.put("/api/heroes", json=[{"id": 1, "name": unique("Ided"), "level": 3}])
    assert r.status_code == 500
    assert pairs(api.get("/api/heroes")) == before


def test_empty_villain_roster(api, restore):
    restore("villains")
    assert api.c.put("/api/villains", json=[]).status_code == 201
    assert api.get("/api/villains") == []
    assert api.c.get("/api/villains/random").status_code == 404
    pair = api.get("/api/fights/randomfighters")
    assert pair["villain"] == FALLBACK_VILLAIN
    assert pair["hero"]["name"] != FALLBACK_HERO["name"]


def test_delete_all_heroes(api, restore):
    restore("heroes")
    r = api.c.delete("/api/heroes")
    assert r.status_code == 204
    assert api.get("/api/heroes") == []
    assert api.c.get("/api/heroes/random").status_code == 404
    pair = api.get("/api/fights/randomfighters")
    assert pair["hero"] == FALLBACK_HERO
    assert pair["villain"]["name"] != FALLBACK_VILLAIN["name"]


def test_both_rosters_empty(api, restore):
    restore("heroes")
    restore("villains")
    assert api.c.delete("/api/heroes").status_code == 204
    assert api.c.delete("/api/villains").status_code == 204
    pair = api.get("/api/fights/randomfighters")
    assert pair == {"hero": FALLBACK_HERO, "villain": FALLBACK_VILLAIN}
    f = api.fight(pair)
    assert f["winnerName"] == FALLBACK_VILLAIN["name"]
