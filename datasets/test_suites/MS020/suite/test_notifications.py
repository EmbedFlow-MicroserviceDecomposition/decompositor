import pytest

PATH = "/notifications/recipients/current"


def settings(active=True, frequency="WEEKLY", **extra):
    return {"active": active, "frequency": frequency, **extra}


def recipient(email="me@example.com", **types):
    return {"email": email, "scheduledNotifications": types or {"REMIND": settings(), "BACKUP": settings(False, "MONTHLY")}}


def strip_last_notified(body):
    return {**body, "scheduledNotifications": {
        t: {k: v for k, v in s.items() if k != "lastNotified"} for t, s in body["scheduledNotifications"].items()}}


def test_new_user_has_no_settings(user):
    r = user.get(PATH)
    assert r.status_code == 200
    assert r.content == b""


def test_saved_settings_are_returned(user):
    body = recipient()
    r = user.put(PATH, json=body)
    assert r.status_code == 200
    saved = r.json()
    assert strip_last_notified(saved) == {"accountName": user.name, **body}
    assert all(s["lastNotified"] for s in saved["scheduledNotifications"].values())
    assert user.ok(PATH) == saved


@pytest.mark.parametrize("frequency", ["WEEKLY", "MONTHLY", "QUARTERLY"])
@pytest.mark.parametrize("kind", ["REMIND", "BACKUP"])
def test_each_kind_and_frequency(user, kind, frequency):
    body = recipient(**{kind: settings(True, frequency)})
    r = user.put(PATH, json=body)
    assert r.status_code == 200
    assert strip_last_notified(user.ok(PATH)) == {"accountName": user.name, **body}


def test_given_last_notified_is_kept(user):
    when = "2020-01-02T03:04:05.000+0000"
    body = recipient(BACKUP=settings(True, "QUARTERLY", lastNotified=when))
    assert user.put(PATH, json=body).json()["scheduledNotifications"]["BACKUP"]["lastNotified"] == when
    assert user.ok(PATH)["scheduledNotifications"]["BACKUP"]["lastNotified"] == when


def test_save_replaces_settings(user):
    user.put(PATH, json=recipient())
    update = recipient("new@example.org", REMIND=settings(False, "QUARTERLY"))
    assert user.put(PATH, json=update).status_code == 200
    assert strip_last_notified(user.ok(PATH)) == {"accountName": user.name, **update}


def test_empty_schedule_is_accepted(user):
    body = {"email": "me@example.com", "scheduledNotifications": {}}
    assert user.put(PATH, json=body).status_code == 200
    assert user.ok(PATH) == {"accountName": user.name, **body}


def test_account_name_in_body_is_ignored(api, user):
    other = api.new_user()
    r = user.put(PATH, json={**recipient(), "accountName": other.name})
    assert r.status_code == 200
    assert r.json()["accountName"] == user.name
    assert other.get(PATH).content == b""


def test_settings_are_per_user(api):
    a, b = api.new_user(), api.new_user()
    a.put(PATH, json=recipient("a@example.com"))
    b.put(PATH, json=recipient("b@example.com"))
    assert a.ok(PATH)["email"] == "a@example.com"
    assert b.ok(PATH)["email"] == "b@example.com"


@pytest.mark.parametrize("email", [None, "nope", "a@", "@b.com", "a b@c.com"])
def test_invalid_email_is_rejected(user, email):
    assert user.put(PATH, json=recipient(email)).status_code == 400
    assert user.get(PATH).content == b""


@pytest.mark.parametrize("bad", [settings(None), settings(frequency=None), settings(frequency="DAILY"),
                                 settings(active="sometimes")])
def test_invalid_settings_are_rejected(user, bad):
    assert user.put(PATH, json=recipient(REMIND=bad)).status_code == 400


def test_unknown_notification_kind_is_rejected(user):
    assert user.put(PATH, json=recipient(WEEKLY_DIGEST=settings())).status_code == 400


@pytest.mark.parametrize("content", [b"", b"{bad"])
def test_unreadable_body_is_rejected(user, content):
    r = user.put(PATH, content=content, headers={"Content-Type": "application/json"})
    assert r.status_code == 400


@pytest.mark.quirk
def test_missing_schedule_is_a_server_error(user):
    assert user.put(PATH, json={"email": "me@example.com"}).status_code == 500
    assert user.get(PATH).content == b""


def test_rejected_save_keeps_earlier_settings(user):
    saved = user.put(PATH, json=recipient()).json()
    assert user.put(PATH, json=recipient("broken")).status_code == 400
    assert user.ok(PATH) == saved
