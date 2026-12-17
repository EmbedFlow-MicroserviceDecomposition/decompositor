import pytest

from conftest import FRIEND_FIELDS


def test_add_friend_returns_friendship(api):
    a, b = api.users(2)
    r = api.add_friend(a["id"], b["id"])
    assert r.status_code == 201
    body = r.json()
    assert set(body) == FRIEND_FIELDS
    assert (body["userId"], body["friendId"]) == (a["id"], b["id"])
    assert isinstance(body["id"], int)


def test_friendship_can_be_read_by_id(api):
    a, b = api.users(2)
    made = api.befriend(a, b)
    r = api.friendship(made["id"])
    assert r.status_code == 200
    assert r.json() == made


def test_friends_list_shows_own_friendships(api):
    a, b, d = api.users(3)
    ab, ad = api.befriend(a, b), api.befriend(a, d)
    assert sorted(api.friends(a["id"]), key=lambda f: f["friendId"]) == sorted([ab, ad], key=lambda f: f["friendId"])


def test_friendships_are_one_way(api):
    a, b = api.users(2)
    api.befriend(a, b)
    assert [f["friendId"] for f in api.friends(a["id"])] == [b["id"]]
    assert api.friends(b["id"]) == []


def test_friendship_can_be_added_in_both_directions(api):
    a, b = api.users(2)
    ab, ba = api.befriend(a, b), api.befriend(b, a)
    assert ab["id"] != ba["id"]
    assert api.friends(a["id"]) == [ab]
    assert api.friends(b["id"]) == [ba]


def test_new_user_has_no_friends(api):
    assert api.friends(api.user()["id"]) == []


def test_friends_of_unknown_user_is_empty(api):
    assert api.friends(999_999_999) == []


@pytest.mark.quirk
def test_unknown_friendship_is_empty(api):
    r = api.friendship(999_999_999)
    assert r.status_code == 200
    assert r.content == b""


@pytest.mark.quirk
def test_duplicate_friendship_is_a_server_error(api):
    a, b = api.users(2)
    made = api.befriend(a, b)
    assert api.add_friend(a["id"], b["id"]).status_code == 500
    assert api.friends(a["id"]) == [made]


@pytest.mark.quirk
def test_befriending_oneself_is_a_server_error(api):
    a = api.user()
    assert api.add_friend(a["id"], a["id"]).status_code == 500
    assert api.friends(a["id"]) == []


@pytest.mark.quirk
@pytest.mark.parametrize("which", ["user", "friend", "both"])
def test_befriending_unknown_users_is_a_server_error(api, which):
    a = api.user()
    uid = 999_999_999 if which in ("user", "both") else a["id"]
    fid = 999_999_998 if which in ("friend", "both") else a["id"]
    assert api.add_friend(uid, fid).status_code == 500
    assert api.friends(uid) == []


def test_add_friend_needs_friend_id(api, client):
    a = api.user()
    assert client.post(f"/friend/v1/users/{a['id']}/commands/addFriend").status_code == 400


@pytest.mark.parametrize("uid,fid", [("abc", "1"), ("1", "abc"), ("1.5", "2")])
def test_non_integer_ids_are_rejected(client, uid, fid):
    assert client.post(f"/friend/v1/users/{uid}/commands/addFriend", params={"friendId": fid}).status_code == 400
    assert client.post(f"/friend/v1/users/{uid}/commands/removeFriend", params={"friendId": fid}).status_code == 400


@pytest.mark.parametrize("path", ["/friend/v1/users/abc/friends", "/friend/v1/friends/abc"])
def test_non_integer_lookup_is_rejected(client, path):
    assert client.get(path).status_code == 400


def test_remove_friend(api):
    a, b, d = api.users(3)
    api.befriend(a, b)
    ad = api.befriend(a, d)
    r = api.remove_friend(a["id"], b["id"])
    assert r.status_code == 204
    assert r.content == b""
    assert api.friends(a["id"]) == [ad]


def test_removed_friendship_can_be_added_again(api):
    a, b = api.users(2)
    first = api.befriend(a, b)
    assert api.remove_friend(a["id"], b["id"]).status_code == 204
    again = api.befriend(a, b)
    assert again["id"] != first["id"]
    assert api.friends(a["id"]) == [again]


def test_remove_only_affects_that_direction(api):
    a, b = api.users(2)
    api.befriend(a, b)
    ba = api.befriend(b, a)
    assert api.remove_friend(a["id"], b["id"]).status_code == 204
    assert api.friends(a["id"]) == []
    assert api.friends(b["id"]) == [ba]


@pytest.mark.quirk
def test_removing_a_missing_friendship_is_a_server_error(api):
    a, b = api.users(2)
    assert api.remove_friend(a["id"], b["id"]).status_code == 500
    api.befriend(b, a)
    # Only b -> a exists, so a -> b is still missing.
    assert api.remove_friend(a["id"], b["id"]).status_code == 500
    assert len(api.friends(b["id"])) == 1


@pytest.mark.quirk
def test_removed_friendship_id_reads_as_empty(api):
    a, b = api.users(2)
    made = api.befriend(a, b)
    api.remove_friend(a["id"], b["id"])
    r = api.friendship(made["id"])
    assert r.status_code == 200
    assert r.content == b""


def test_remove_friend_needs_friend_id(api, client):
    a = api.user()
    assert client.post(f"/friend/v1/users/{a['id']}/commands/removeFriend").status_code == 400
