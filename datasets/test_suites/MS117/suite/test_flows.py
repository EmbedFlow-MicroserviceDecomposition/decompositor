"""Multi-step flows across rosters, fights, narration and statistics."""
from conftest import FALLBACK_NARRATION, fighter, ranking_now, score_of, unique


def test_new_characters_fight_and_are_recorded(api, stream):
    hname, vname = unique("Captain"), unique("Doctor")
    hpath, _ = api.create("heroes", name=hname, level=10, picture="https://img.example/h.png", powers="Shield")
    vpath, _ = api.create("villains", name=vname, level=100, picture="https://img.example/v.png", powers="Doom")
    hero, villain = api.get(hpath), api.get(vpath)
    assert villain["level"] == 50
    s = stream("/stats/winners")
    top = ranking_now(api, s)
    champion, score = top[0]["name"], top[0]["score"]
    loc = api.get("/api/fights/randomlocation")
    picked = lambda c: {k: c[k] for k in ("name", "level", "picture", "powers")}
    # The new characters lose to a ranked fighter, so the ranking does not grow new names.
    f1 = api.fight({"hero": picked(hero), "villain": fighter(name=champion, level=5000), "location": loc})
    f2 = api.fight({"hero": fighter(name=champion, level=5000), "villain": picked(villain)})
    assert f1["loserName"] == hname and f1["loserPowers"] == "Shield" and f1["location"] == loc
    assert f2["loserName"] == vname and f2["loserLevel"] == 50
    assert [x["id"] for x in api.get("/api/fights?size=2")] == [f2["id"], f1["id"]]
    after = s.until(lambda m: score_of(m, champion) == score + 2)
    assert score_of(after, champion) == score + 2
    assert score_of(after, hname) is None and score_of(after, vname) is None


def test_fight_then_narrate_then_image(api):
    pair = api.get("/api/fights/randomfighters")
    f = api.fight({**pair, "location": api.get("/api/fights/randomlocation")})
    narration = api.c.post("/api/fights/narrate", json={
        "winnerTeam": f["winnerTeam"], "winnerName": f["winnerName"], "winnerPowers": f["winnerPowers"],
        "winnerLevel": f["winnerLevel"], "loserTeam": f["loserTeam"], "loserName": f["loserName"],
        "loserPowers": f["loserPowers"], "loserLevel": f["loserLevel"],
        "location": {"name": f["location"]["name"], "description": f["location"]["description"]}})
    assert narration.status_code == 200 and narration.text.strip() == FALLBACK_NARRATION
    image = api.c.post("/api/fights/narrate/image", json={"narration": narration.text,
                                                          "winnerPictureUrl": f["winnerPicture"],
                                                          "loserPictureUrl": f["loserPicture"]})
    assert image.status_code == 200 and image.json()["imageUrl"]


def test_character_edits_do_not_change_past_fights(api):
    vpath, _ = api.create("villains", name=unique("Past"), level=20, picture="https://img.example/p.png", powers="Old")
    villain = api.get(vpath)
    f = api.fight({"hero": fighter(level=900), "villain": {k: villain[k] for k in ("name", "level", "picture", "powers")}})
    assert api.c.patch(vpath, json={"name": unique("Renamed"), "powers": "New"}).status_code == 200
    api.c.delete(vpath)
    again = api.get(f"/api/fights/{f['id']}")
    assert again["loserName"] == villain["name"] and again["loserPowers"] == "Old"


def test_updated_character_seen_by_lookup(api):
    path, _ = api.create("villains", level=40)
    new_name = unique("Reborn")
    assert api.c.put(path, json={"name": new_name, "level": 333, "powers": "Rebirth"}).status_code == 204
    found = api.named("villains", new_name)
    assert len(found) == 1 and found[0]["level"] == 333 and found[0]["powers"] == "Rebirth"


def test_full_character_lifecycle(api):
    kind = "heroes"
    path, body = api.create(kind, level=10, otherName="Secret")
    assert api.get(path)["otherName"] == "Secret"
    assert api.c.patch(path, json={"level": 11}).json()["level"] == 11
    assert api.c.put(path, json={"name": body["name"], "level": 12}).status_code == 204
    assert "otherName" not in api.get(path)
    assert api.c.delete(path).status_code == 204
    assert api.c.get(path).status_code == 404
    assert api.c.patch(path, json={"level": 13}).status_code == 404
    assert api.c.put(path, json={"name": body["name"], "level": 13}).status_code == 404
