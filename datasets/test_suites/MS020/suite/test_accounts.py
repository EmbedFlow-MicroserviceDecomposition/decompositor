import pytest

from conftest import item, saving

DEMO = {
    "name": "demo",
    "note": "demo note",
    "incomes": [item("Salary", 42000, period="YEAR", icon="wallet"),
                item("Scholarship", 500, period="MONTH", icon="edu")],
    "expenses": [item("Rent", 1300, icon="home"), item("Utilities", 120, icon="utilities"),
                 item("Meal", 20, period="DAY", icon="meal"), item("Gas", 240, icon="gas"),
                 item("Vacation", 3500, "EUR", "YEAR", "island"), item("Phone", 30, "EUR", "MONTH", "phone"),
                 item("Gym", 700, period="YEAR", icon="sport")],
    "saving": saving(5900, "USD", 3.32, True, False),
}

FULL = {
    "incomes": [item("Salary", 1200, "EUR", "MONTH", "wallet"), item("Bonus", 50.5, "USD", "YEAR", "gift")],
    "expenses": [item("Rent", 30, "USD", "DAY", "home"), item("Phone", 999.99, "RUB", "QUARTER", "phone")],
    "saving": saving(800, "RUB", 2.5, True, False),
    "note": "monthly budget",
}


def without_last_seen(account):
    return {k: v for k, v in account.items() if k != "lastSeen"}


def test_demo_account_is_public(client):
    r = client.get("/accounts/demo")
    assert r.status_code == 200
    body = r.json()
    assert body["lastSeen"]
    assert without_last_seen(body) == DEMO


def test_demo_account_with_token(user):
    assert without_last_seen(user.ok("/accounts/demo")) == DEMO


def test_new_account_is_empty(user):
    body = user.ok("/accounts/current")
    assert body["name"] == user.name
    assert body["incomes"] is None and body["expenses"] is None and body["note"] is None
    assert body["saving"] == saving()


def test_saved_account_is_returned(user):
    r = user.put("/accounts/current", json=FULL)
    assert r.status_code == 200
    assert r.content == b""
    body = user.ok("/accounts/current")
    assert without_last_seen(body) == {"name": user.name, **FULL}


def test_save_replaces_lists_and_note(user):
    user.save_account(FULL)
    update = {"incomes": [item("Freelance", 10, period="HOUR")], "expenses": [], "saving": saving(1),
              "note": None}
    user.save_account(update)
    assert without_last_seen(user.ok("/accounts/current")) == {"name": user.name, **update}


def test_lists_may_be_omitted(user):
    user.save_account({"saving": saving(5)})
    body = user.ok("/accounts/current")
    assert body["incomes"] is None and body["expenses"] is None
    assert body["saving"] == saving(5)


def test_name_and_unknown_fields_in_body_are_ignored(user):
    user.save_account({**FULL, "name": "demo", "colour": "pink"})
    body = user.ok("/accounts/current")
    assert body["name"] == user.name
    assert "colour" not in body
    assert without_last_seen(user.ok("/accounts/demo")) == DEMO


def test_values_are_kept_as_sent(user):
    body = {"incomes": [item("Ünïcødé 収入", 0.01, "EUR", "DAY", "")], "expenses": [item("Neg", -12.5)],
            "saving": saving(0, "EUR", -1, False, True), "note": "line1\nline2 ✓"}
    user.save_account(body)
    assert without_last_seen(user.ok("/accounts/current")) == {"name": user.name, **body}


@pytest.mark.parametrize("length", [1, 20])
def test_item_title_length_limits_are_inclusive(user, length):
    body = {"incomes": [item("t" * length, 1)], "expenses": [], "saving": saving()}
    assert user.put("/accounts/current", json=body).status_code == 200
    assert user.ok("/accounts/current")["incomes"][0]["title"] == "t" * length


@pytest.mark.parametrize("length", [0, 21])
def test_item_title_outside_limits_is_rejected(user, length):
    body = {"incomes": [], "expenses": [item("t" * length, 1)], "saving": saving()}
    assert user.put("/accounts/current", json=body).status_code == 400


@pytest.mark.parametrize("length,status", [(0, 200), (20000, 200), (20001, 400)])
def test_note_length_limit(user, length, status):
    assert user.put("/accounts/current", json={"saving": saving(), "note": "n" * length}).status_code == status


@pytest.mark.parametrize("field", ["title", "amount", "currency", "period", "icon"])
def test_item_fields_are_required(user, field):
    bad = item("Rent", 10)
    bad[field] = None
    assert user.put("/accounts/current", json={"incomes": [bad], "saving": saving()}).status_code == 400
    del bad[field]
    assert user.put("/accounts/current", json={"expenses": [bad], "saving": saving()}).status_code == 400


@pytest.mark.parametrize("field", ["amount", "currency", "interest", "deposit", "capitalization"])
def test_saving_fields_are_required(user, field):
    bad = saving(10)
    bad[field] = None
    assert user.put("/accounts/current", json={"saving": bad}).status_code == 400


def test_saving_is_required(user):
    assert user.put("/accounts/current", json={"incomes": [], "expenses": []}).status_code == 400


@pytest.mark.parametrize("where,field,value", [
    ("item", "currency", "GBP"), ("item", "period", "WEEK"), ("item", "amount", "lots"),
    ("saving", "currency", "usd"), ("saving", "deposit", "maybe"),
])
def test_invalid_values_are_rejected(user, where, field, value):
    body = {"incomes": [item("Rent", 10)], "saving": saving(10)}
    target = body["incomes"][0] if where == "item" else body["saving"]
    target[field] = value
    assert user.put("/accounts/current", json=body).status_code == 400


@pytest.mark.parametrize("content", [b"", b"{bad", b"null"])
def test_unreadable_body_is_rejected(user, content):
    r = user.put("/accounts/current", content=content, headers={"Content-Type": "application/json"})
    assert r.status_code == 400


def test_rejected_save_changes_nothing(user):
    user.save_account(FULL)
    bad = {**FULL, "incomes": [item("x" * 21, 1)]}
    assert user.put("/accounts/current", json=bad).status_code == 400
    assert without_last_seen(user.ok("/accounts/current")) == {"name": user.name, **FULL}


def test_users_cannot_read_other_accounts(api, user):
    other = api.new_user()
    assert user.get(f"/accounts/{other.name}").status_code == 403
    assert user.get(f"/accounts/{user.name}").status_code == 403


def test_accounts_are_isolated(api):
    a, b = api.new_user(), api.new_user()
    a.save_account(FULL)
    assert b.ok("/accounts/current")["incomes"] is None
    assert a.ok("/accounts/current")["name"] == a.name
