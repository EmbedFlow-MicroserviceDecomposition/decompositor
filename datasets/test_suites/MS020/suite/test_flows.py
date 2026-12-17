from conftest import item, latest, saving


def test_web_ui_is_served(client):
    r = client.get("/")
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/html")
    assert "Piggy Metrics" in r.text


def test_new_user_journey(api):
    """Sign up, log in, fill in the budget, see statistics, set notifications, come back later."""
    user = api.new_user()
    assert user.ok("/accounts/current")["saving"] == saving()

    budget = {"incomes": [item("Salary", 36000, "USD", "YEAR"), item("Tutoring", 40, "EUR", "HOUR")],
              "expenses": [item("Rent", 900, "USD", "MONTH"), item("Food", 15, "USD", "DAY"),
                           item("Phone", 1500, "RUB", "MONTH")],
              "saving": saving(2500, "EUR", 1.5, True, True), "note": "first budget"}
    user.save_account(budget)
    account = user.ok("/accounts/current")
    assert {k: account[k] for k in budget} == budget

    point = latest(user.statistics(until=bool))
    assert {m["title"] for m in point["incomes"]} == {"Salary", "Tutoring"}
    assert {m["title"] for m in point["expenses"]} == {"Rent", "Food", "Phone"}

    prefs = {"email": "journey@example.com",
             "scheduledNotifications": {"BACKUP": {"active": True, "frequency": "MONTHLY"}}}
    assert user.put("/notifications/recipients/current", json=prefs).status_code == 200

    # Log in again with the password: same account, same data.
    again = api.token(user.name)
    assert again.status_code == 200
    headers = {"Authorization": f"Bearer {again.json()['access_token']}"}
    assert api.c.get("/accounts/current", headers=headers).json()["note"] == "first budget"
    assert api.c.get("/notifications/recipients/current", headers=headers).json()["email"] == "journey@example.com"


def test_session_renewal_keeps_data(api, user):
    user.save_account({"incomes": [item("A", 1)], "expenses": [], "saving": saving(7)})
    fresh = api.refresh(user.token["refresh_token"]).json()
    headers = {"Authorization": f"Bearer {fresh['access_token']}"}
    assert api.c.get("/accounts/current", headers=headers).json()["saving"] == saving(7)
    assert latest(api.c.get("/statistics/current", headers=headers).json())["id"]["account"] == user.name


def test_two_users_do_not_see_each_other(api):
    alice, bob = api.new_user(), api.new_user()
    alice.save_account({"incomes": [item("Alice", 5)], "expenses": [], "saving": saving(1), "note": "alice"})
    bob.save_account({"incomes": [], "expenses": [item("Bob", 6)], "saving": saving(2), "note": "bob"})
    alice.put("/notifications/recipients/current", json={"email": "alice@example.com", "scheduledNotifications": {}})

    assert alice.ok("/accounts/current")["note"] == "alice"
    assert bob.ok("/accounts/current")["note"] == "bob"
    assert {m["title"] for m in latest(alice.statistics(until=bool))["incomes"]} == {"Alice"}
    assert {m["title"] for m in latest(bob.statistics(until=bool))["expenses"]} == {"Bob"}
    assert bob.get("/notifications/recipients/current").content == b""
    assert bob.get(f"/accounts/{alice.name}").status_code == 403
