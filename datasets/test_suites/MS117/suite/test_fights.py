"""Fights: performing and storing fights, listing and paging, random fighters and locations."""
from datetime import datetime

import pytest

from conftest import FALLBACK_HERO, FALLBACK_VILLAIN, LOCATIONS, fighter, hero_wins, unique, villain_wins

FIGHT_FIELDS = {"id", "fightDate", "winnerName", "winnerLevel", "winnerPowers", "winnerPicture", "loserName",
                "loserLevel", "loserPowers", "loserPicture", "winnerTeam", "loserTeam", "location"}


def parse_date(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


# ---- hello ----

@pytest.mark.parametrize("path,text", [
    ("/api/fights/hello", "Hello Fight Resource"),
    ("/api/fights/hello/heroes", "Hello Hero Resource"),
    ("/api/fights/hello/villains", "Hello Villain Resource"),
    ("/api/fights/hello/narration", "Hello Narration Resource"),
    ("/api/fights/hello/locations", "Hello Location Service"),
])
def test_hello(client, path, text):
    r = client.get(path)
    assert r.status_code == 200
    assert r.text == text


# ---- performing fights ----

def test_hero_wins_fight(api):
    body = hero_wins()
    r = api.c.post("/api/fights", json=body)
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("application/json")
    f = r.json()
    h, v = body["hero"], body["villain"]
    assert (f["winnerName"], f["winnerLevel"], f["winnerPowers"], f["winnerPicture"]) == \
        (h["name"], h["level"], h["powers"], h["picture"])
    assert (f["loserName"], f["loserLevel"], f["loserPowers"], f["loserPicture"]) == \
        (v["name"], v["level"], v["powers"], v["picture"])
    assert (f["winnerTeam"], f["loserTeam"]) == ("heroes", "villains")


def test_villain_wins_fight(api):
    body = villain_wins()
    f = api.fight(body)
    assert f["winnerName"] == body["villain"]["name"] and f["loserName"] == body["hero"]["name"]
    assert f["winnerLevel"] == body["villain"]["level"] and f["loserLevel"] == body["hero"]["level"]
    assert (f["winnerTeam"], f["loserTeam"]) == ("villains", "heroes")


@pytest.mark.parametrize("hero_level,villain_level", [(120, 100), (1000, 980), (21, 1)])
def test_hero_wins_when_20_levels_above(api, hero_level, villain_level):
    for _ in range(3):
        f = api.fight({"hero": fighter(level=hero_level), "villain": fighter(level=villain_level)})
        assert f["winnerTeam"] == "heroes"


@pytest.mark.parametrize("hero_level,villain_level", [(100, 119), (1, 500), (0, 45)])
def test_villain_wins_when_19_levels_above(api, hero_level, villain_level):
    for _ in range(3):
        f = api.fight({"hero": fighter(level=hero_level), "villain": fighter(level=villain_level)})
        assert f["winnerTeam"] == "villains"


def test_close_fights_can_go_either_way(api):
    teams = {api.fight({"hero": fighter(level=100), "villain": fighter(level=100)})["winnerTeam"] for _ in range(30)}
    assert teams == {"heroes", "villains"}


def test_fight_response_shape(api):
    f = api.fight(hero_wins())
    assert set(f) <= FIGHT_FIELDS
    assert isinstance(f["id"], str) and f["id"]
    assert parse_date(f["fightDate"]).tzinfo is not None
    assert "location" not in f


def test_fight_ids_are_distinct(api):
    body = hero_wins()
    assert api.fight(body)["id"] != api.fight(body)["id"]


def test_fight_keeps_location(api):
    loc = {"name": "Gotham City", "description": "A dark city", "picture": "https://img.example/gotham.png"}
    f = api.fight(hero_wins(location=loc))
    assert f["location"] == loc
    assert api.get(f"/api/fights/{f['id']}")["location"] == loc


def test_fight_location_partial(api):
    f = api.fight(hero_wins(location={"name": "Nowhere Special"}))
    assert f["location"]["name"] == "Nowhere Special"


def test_fight_without_powers_accepted(api):
    body = hero_wins(hero=fighter(level=1000, powers=None))
    f = api.fight(body)
    assert f["winnerName"] == body["hero"]["name"]
    assert f.get("winnerPowers") is None


@pytest.mark.parametrize("level", [0, -5])
def test_fight_accepts_non_positive_levels(api, level):
    f = api.fight(villain_wins(hero=fighter(level=level)))
    assert f["loserLevel"] == level and f["winnerTeam"] == "villains"


def test_fighter_names_need_not_exist_in_rosters(api):
    body = hero_wins()
    assert api.named("heroes", body["hero"]["name"]) == []
    assert api.fight(body)["winnerName"] == body["hero"]["name"]


@pytest.mark.parametrize("bad", [
    {"hero": fighter()},
    {"villain": fighter()},
    {},
    {"hero": {"name": "Missing Bits"}, "villain": fighter()},
    {"hero": fighter(name=""), "villain": fighter()},
    {"hero": fighter(picture=None), "villain": fighter()},
    {"hero": fighter(level=None), "villain": fighter()},
    {"hero": fighter(), "villain": fighter(name=None)},
    {"hero": fighter(), "villain": fighter(picture="")},
], ids=["no-villain", "no-hero", "empty", "hero-incomplete", "hero-name-empty", "hero-no-picture",
        "hero-no-level", "villain-no-name", "villain-picture-empty"])
def test_invalid_fight_rejected(client, bad):
    before = len(client.get("/api/fights").json())
    r = client.post("/api/fights", json=bad)
    assert r.status_code == 400
    assert len(client.get("/api/fights").json()) == before


def test_malformed_fight_rejected(client):
    r = client.post("/api/fights", content=b"nope", headers={"Content-Type": "application/json"})
    assert r.status_code == 400


# ---- reading fights ----

def test_get_fight_by_id(api):
    f = api.fight(hero_wins())
    got = api.get(f"/api/fights/{f['id']}")
    same = lambda d: {k: v for k, v in d.items() if k not in ("fightDate", "location")}
    assert same(got) == same(f)
    assert abs((parse_date(got["fightDate"]) - parse_date(f["fightDate"])).total_seconds()) < 0.002


def test_fight_without_location_reads_back_empty_location(api):
    f = api.fight(hero_wins())
    assert "location" not in f
    assert api.get(f"/api/fights/{f['id']}")["location"] == {}
    listed = [x for x in api.get("/api/fights?size=1") if x["id"] == f["id"]]
    assert listed and listed[0]["location"] == {}


def test_get_unknown_fight_is_404(client):
    r = client.get("/api/fights/0123456789abcdef01234567")
    assert r.status_code == 404


@pytest.mark.quirk
def test_get_malformed_fight_id_is_server_error(client):
    assert client.get("/api/fights/not-an-id").status_code == 500


def test_list_without_paging_has_all_fights_in_creation_order(api):
    ids = [api.fight(hero_wins())["id"] for _ in range(3)]
    listed = [f["id"] for f in api.get("/api/fights")]
    assert [i for i in listed if i in ids] == ids
    assert listed[-3:] == ids


def test_list_items_have_fight_shape(api):
    api.fight(hero_wins())
    for f in api.get("/api/fights"):
        assert set(f) <= FIGHT_FIELDS and f["id"] and f["winnerTeam"] in ("heroes", "villains")


def test_paging_newest_first(api):
    ids = [api.fight(hero_wins())["id"] for _ in range(3)]
    page = api.get("/api/fights?size=3")
    assert [f["id"] for f in page] == ids[::-1]


def test_paging_second_page(api):
    ids = [api.fight(hero_wins())["id"] for _ in range(4)]
    assert [f["id"] for f in api.get("/api/fights?page=1&size=2")] == [ids[1], ids[0]]
    assert [f["id"] for f in api.get("/api/fights?page=0&size=2")] == [ids[3], ids[2]]


def test_page_parameter_alone_uses_size_20(api):
    for _ in range(21):
        api.fight(hero_wins())
    page = api.get("/api/fights?page=0")
    assert len(page) == 20
    dates = [parse_date(f["fightDate"]) for f in page]
    assert dates == sorted(dates, reverse=True)


def test_size_parameter_alone_starts_at_first_page(api):
    last = api.fight(hero_wins())["id"]
    assert [f["id"] for f in api.get("/api/fights?size=1")] == [last]


def test_size_zero_treated_as_one(api):
    last = api.fight(hero_wins())["id"]
    assert [f["id"] for f in api.get("/api/fights?size=0")] == [last]


def test_size_capped_at_100(api):
    total = len(api.get("/api/fights"))
    while total < 101:
        api.fight(hero_wins())
        total += 1
    assert len(api.get("/api/fights?size=1000")) == 100


def test_negative_page_treated_as_first(api):
    api.fight(hero_wins())
    assert api.get("/api/fights?page=-3&size=2") == api.get("/api/fights?page=0&size=2")


def test_page_beyond_end_is_empty(client):
    assert client.get("/api/fights?page=100000&size=50").json() == []


def test_non_numeric_paging_rejected(client):
    assert client.get("/api/fights?size=abc").status_code == 400
    assert client.get("/api/fights?page=x").status_code == 400


# ---- random fighters and locations ----

def test_random_fighters_come_from_rosters(api):
    pair = api.get("/api/fights/randomfighters")
    for side, kind in (("hero", "heroes"), ("villain", "villains")):
        f = pair[side]
        assert {"name", "level", "picture"} <= set(f) <= {"name", "level", "picture", "powers"}
        matches = api.named(kind, f["name"])
        assert matches, f"{side} not in roster"
        assert any(m["level"] == f["level"] and m.get("picture") == f["picture"] for m in matches)


def test_random_fighters_vary(api):
    pairs = [api.get("/api/fights/randomfighters") for _ in range(20)]
    assert len({p["hero"]["name"] for p in pairs}) >= 5
    assert len({p["villain"]["name"] for p in pairs}) >= 5


def test_random_fighters_are_not_fallbacks(api):
    pair = api.get("/api/fights/randomfighters")
    assert pair["hero"]["name"] != FALLBACK_HERO["name"] and pair["villain"]["name"] != FALLBACK_VILLAIN["name"]


def test_random_location(client):
    r = client.get("/api/fights/randomlocation")
    assert r.status_code == 200
    loc = r.json()
    assert set(loc) == {"name", "description", "picture"}
    assert loc["name"] in LOCATIONS
    assert loc["description"] and loc["picture"].startswith("https://")


def test_random_locations_vary_and_stay_in_seed_set(client):
    names = [client.get("/api/fights/randomlocation").json()["name"] for _ in range(40)]
    assert set(names) <= LOCATIONS
    assert len(set(names)) >= 5


def test_random_location_is_stable_per_name(client):
    seen = {}
    for _ in range(30):
        loc = client.get("/api/fights/randomlocation").json()
        assert seen.setdefault(loc["name"], loc) == loc


def test_random_pick_feeds_a_fight(api):
    pair = api.get("/api/fights/randomfighters")
    loc = api.get("/api/fights/randomlocation")
    f = api.fight({**pair, "location": loc})
    assert {f["winnerName"], f["loserName"]} == {pair["hero"]["name"], pair["villain"]["name"]}
    assert f["location"] == loc
