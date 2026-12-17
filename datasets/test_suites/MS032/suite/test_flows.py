from conftest import USERS


def test_small_social_network(api):
    """Several people join, connect, get suggestions, rename, and drop a connection."""
    ann, bob, cat, dan, eve = api.users(5)
    api.befriend(ann, bob)
    api.befriend(ann, cat)
    api.befriend(bob, dan)
    api.befriend(cat, dan)
    api.befriend(dan, eve)

    assert api.ranked(ann, {dan["id"]: 2}) == {dan["id"]: 2}
    assert api.ranked(eve, {bob["id"]: 1, cat["id"]: 1}) == {bob["id"]: 1, cat["id"]: 1}
    assert api.mutual_ids(ann, dan, {bob["id"], cat["id"]}) == {bob["id"], cat["id"]}

    # Ann follows the suggestion; Dan is no longer suggested and Eve becomes one.
    api.befriend(ann, dan)
    assert api.ranked(ann, {eve["id"]: 1}) == {eve["id"]: 1}

    api.update_user(eve["id"], {"id": eve["id"], "firstName": "Evelyn", "lastName": eve["lastName"]})
    assert api.get_user(eve["id"]).json()["firstName"] == "Evelyn"

    # Dan leaves Eve; Ann has nobody left to discover.
    assert api.remove_friend(dan["id"], eve["id"]).status_code == 204
    assert api.ranked(ann, {}) == {}
    assert {f["friendId"] for f in api.friends(ann["id"])} == {bob["id"], cat["id"], dan["id"]}


def test_separate_networks_do_not_mix(api):
    a1, a2, a3, b1, b2, b3 = api.users(6)
    api.befriend(a1, a2)
    api.befriend(a2, a3)
    api.befriend(b1, b2)
    api.befriend(b2, b3)
    assert api.ranked(a1, {a3["id"]: 1}) == {a3["id"]: 1}
    assert api.ranked(b1, {b3["id"]: 1}) == {b3["id"]: 1}
    assert api.mutual(a1["id"], b3["id"]).json() == []


def test_unknown_routes_are_not_found(client):
    assert client.get("/nothing-here").status_code == 404
    assert client.delete(f"{USERS}/1").status_code in (404, 405)
