"""Recommendations and mutual friends treat each friendship as a link in either direction.

A recommendation's weight counts the distinct paths me - friend - candidate that use
two different friendships. Candidates already linked to me are excluded.
"""
import pytest

from conftest import _settle as settle, quietly


def test_new_user_has_no_recommendations(api):
    a = api.users(1)[0]
    assert quietly(lambda: api.recommend(a["id"]).json()) == []


def test_unknown_user_has_no_recommendations(api):
    r = api.recommend(999_999_999)
    assert r.status_code == 200
    assert r.json() == []


def test_friend_of_a_friend_is_recommended(api):
    a, b, d = api.users(3)
    api.befriend(a, b)
    api.befriend(b, d)
    assert api.ranked(a, {d["id"]: 1}) == {d["id"]: 1}
    # The link counts in both directions.
    assert api.ranked(d, {a["id"]: 1}) == {a["id"]: 1}
    assert api.ranked(b, {}) == {}


def test_recommendation_shows_the_user(api):
    a, b, d = api.users(3)
    api.befriend(a, b)
    api.befriend(d, b)
    api.ranked(a, {d["id"]: 1})
    [entry] = api.recommend(a["id"]).json()
    assert entry["weight"] == 1
    assert (entry["user"]["id"], entry["user"]["firstName"], entry["user"]["lastName"]) == \
           (d["id"], d["firstName"], d["lastName"])


def test_weight_counts_mutual_friends_and_orders_results(api):
    me, f1, f2, f3, many, some, one = api.users(7)
    for f in (f1, f2, f3):
        api.befriend(me, f)
        api.befriend(f, many)
    api.befriend(f1, some)
    api.befriend(some, f2)
    api.befriend(one, f3)
    expected = {many["id"]: 3, some["id"]: 2, one["id"]: 1}
    assert api.ranked(me, expected) == expected
    weights = [e["weight"] for e in api.recommend(me["id"]).json()]
    assert weights == sorted(weights, reverse=True)


def test_existing_friends_are_not_recommended(api):
    a, b, d = api.users(3)
    api.befriend(a, b)
    api.befriend(b, d)
    api.ranked(a, {d["id"]: 1})
    api.befriend(d, a)
    assert api.ranked(a, {}) == {}


def test_removing_a_friendship_updates_recommendations(api):
    a, b, d, e = api.users(4)
    api.befriend(a, b)
    api.befriend(b, d)
    api.befriend(a, e)
    api.befriend(e, d)
    assert api.ranked(a, {d["id"]: 2}) == {d["id"]: 2}
    api.remove_friend(e["id"], d["id"])
    assert api.ranked(a, {d["id"]: 1}) == {d["id"]: 1}
    api.remove_friend(b["id"], d["id"])
    assert api.ranked(a, {}) == {}


def test_renamed_user_shows_new_name(api):
    a, b, d = api.users(3)
    api.befriend(a, b)
    api.befriend(b, d)
    api.ranked(a, {d["id"]: 1})
    api.update_user(d["id"], {"id": d["id"], "firstName": "Renamed", "lastName": "Person"})
    expected = {d["id"]: ("Renamed", "Person")}
    names = settle(lambda: {e["user"]["id"]: (e["user"]["firstName"], e["user"]["lastName"])
                            for e in api.recommend(a["id"]).json()}, expected)
    assert names == expected


@pytest.mark.quirk
def test_reciprocal_friendship_recommends_oneself_and_counts_twice(api):
    a, b, d = api.users(3)
    api.befriend(a, b)
    api.befriend(b, a)
    api.befriend(b, d)
    expected = {a["id"]: 2, d["id"]: 2}
    assert api.ranked(a, expected) == expected


def test_mutual_friends(api):
    a, b, m1, m2, other = api.users(5)
    api.befriend(a, m1)
    api.befriend(m1, b)
    api.befriend(m2, a)
    api.befriend(b, m2)
    api.befriend(a, other)
    assert api.mutual_ids(a, b, {m1["id"], m2["id"]}) == {m1["id"], m2["id"]}
    assert api.mutual_ids(b, a, {m1["id"], m2["id"]}) == {m1["id"], m2["id"]}


def test_mutual_friends_show_the_users(api):
    a, b, m = api.users(3)
    api.befriend(a, m)
    api.befriend(b, m)
    api.mutual_ids(a, b, {m["id"]})
    [user] = api.mutual(a["id"], b["id"]).json()
    assert (user["id"], user["firstName"], user["lastName"]) == (m["id"], m["firstName"], m["lastName"])


def test_mutual_friends_listed_once(api):
    a, b, m = api.users(3)
    for x, y in ((a, m), (m, a), (b, m), (m, b)):
        api.befriend(x, y)
    api.mutual_ids(a, b, {m["id"]})
    assert len(api.mutual(a["id"], b["id"]).json()) == 1


def test_no_mutual_friends(api):
    a, b, d = api.users(3)
    api.befriend(a, b)
    api.befriend(b, d)
    api.ranked(a, {d["id"]: 1})
    assert api.mutual(a["id"], b["id"]).json() == []
    assert api.mutual(a["id"], 999_999_999).json() == []


def test_removing_a_friendship_updates_mutual_friends(api):
    a, b, m = api.users(3)
    api.befriend(a, m)
    api.befriend(b, m)
    assert api.mutual_ids(a, b, {m["id"]}) == {m["id"]}
    api.remove_friend(b["id"], m["id"])
    assert api.mutual_ids(a, b, set()) == set()


def test_mutual_friends_need_friend_id(api, client):
    assert client.get("/recommendation/v1/users/1/commands/findMutualFriends").status_code == 400


@pytest.mark.parametrize("path", ["/recommendation/v1/users/abc/commands/recommendFriends",
                                  "/recommendation/v1/users/abc/commands/findMutualFriends?friendId=1"])
def test_non_integer_ids_are_rejected(client, path):
    assert client.get(path).status_code == 400


@pytest.mark.quirk
def test_failed_friendship_changes_nothing(api):
    a, b, d = api.users(3)
    api.befriend(a, b)
    api.befriend(b, d)
    api.ranked(a, {d["id"]: 1})
    assert api.add_friend(a["id"], b["id"]).status_code == 500
    assert api.add_friend(a["id"], 999_999_999).status_code == 500
    assert quietly(lambda: api.ranked(a, {d["id"]: 1})) == {d["id"]: 1}
