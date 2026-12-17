from decimal import Decimal

import pytest

from conftest import daily, dec, item, latest, saving, to_usd

POINT_FIELDS = {"id", "incomes", "expenses", "statistics", "rates"}


def metrics(items):
    return {(m["title"], dec(m["amount"])) for m in items}


def expected_metrics(items):
    return {(i["title"], daily(i["amount"], i["currency"], i["period"])) for i in items}


def check_point(point, name, account):
    assert set(point) == POINT_FIELDS
    assert point["id"]["account"] == name
    assert point["id"]["date"]
    incomes, expenses = expected_metrics(account["incomes"]), expected_metrics(account["expenses"])
    assert metrics(point["incomes"]) == incomes
    assert metrics(point["expenses"]) == expenses
    s = account["saving"]
    assert {k: dec(v) for k, v in point["statistics"].items()} == {
        "INCOMES_AMOUNT": sum((a for _, a in incomes), Decimal(0)),
        "EXPENSES_AMOUNT": sum((a for _, a in expenses), Decimal(0)),
        "SAVING_AMOUNT": to_usd(s["amount"], s["currency"]),
    }
    assert {k: dec(v) for k, v in point["rates"].items()} == {"USD": 1, "EUR": Decimal("0.8"), "RUB": 80}


def saved(user, account):
    user.save_account(account)
    return user.statistics(until=lambda ps: ps and _matches(latest(ps), account))


def _matches(point, account):
    return metrics(point["incomes"]) == expected_metrics(account["incomes"]) and \
        metrics(point["expenses"]) == expected_metrics(account["expenses"])


def test_new_user_has_no_statistics(user):
    assert user.ok("/statistics/current") == []


def test_saving_the_account_records_a_data_point(user):
    account = {"incomes": [item("Salary", 1200, "EUR", "MONTH")], "expenses": [item("Rent", 30, "USD", "DAY")],
               "saving": saving(800, "RUB")}
    points = saved(user, account)
    assert len(points) == 1
    check_point(points[0], user.name, account)


def test_known_normalised_values(user):
    account = {"incomes": [item("Salary", 1200, "EUR", "MONTH")], "expenses": [item("Rent", 30, "USD", "DAY")],
               "saving": saving(800, "RUB")}
    point = saved(user, account)[0]
    assert metrics(point["incomes"]) == {("Salary", Decimal("49.2824"))}
    assert metrics(point["expenses"]) == {("Rent", Decimal("30"))}
    assert dec(point["statistics"]["SAVING_AMOUNT"]) == Decimal("10")


@pytest.mark.parametrize("period", ["YEAR", "QUARTER", "MONTH", "DAY", "HOUR"])
@pytest.mark.parametrize("currency", ["USD", "EUR", "RUB"])
def test_each_period_and_currency_is_normalised(user, period, currency):
    account = {"incomes": [item("In", 1000, currency, period)], "expenses": [item("Out", 7.77, currency, period)],
               "saving": saving(123.45, currency)}
    check_point(latest(saved(user, account)), user.name, account)


def test_totals_add_up_many_items(user):
    account = {"incomes": [item(f"In{i}", 100 * i, ["USD", "EUR", "RUB"][i % 3], "MONTH") for i in range(1, 7)],
               "expenses": [item(f"Out{i}", 3 * i, "USD", ["DAY", "YEAR"][i % 2]) for i in range(1, 9)],
               "saving": saving(0, "EUR")}
    check_point(latest(saved(user, account)), user.name, account)


def test_negative_and_zero_amounts(user):
    account = {"incomes": [item("Refund", -50, "EUR", "QUARTER")], "expenses": [item("Free", 0, "RUB", "DAY")],
               "saving": saving(-10, "USD")}
    check_point(latest(saved(user, account)), user.name, account)


def test_empty_lists_give_zero_totals(user):
    account = {"incomes": [], "expenses": [], "saving": saving(40, "EUR")}
    point = latest(saved(user, account))
    check_point(point, user.name, account)
    assert dec(point["statistics"]["SAVING_AMOUNT"]) == Decimal("50")


def test_titles_differing_in_case_are_separate(user):
    account = {"incomes": [item("Job", 10, period="DAY"), item("JOB", 5, period="DAY")], "expenses": [],
               "saving": saving()}
    point = latest(saved(user, account))
    assert metrics(point["incomes"]) == {("Job", Decimal(10)), ("JOB", Decimal(5))}
    assert dec(point["statistics"]["INCOMES_AMOUNT"]) == Decimal(15)


def test_saving_again_the_same_day_replaces_the_data_point(user):
    first = {"incomes": [item("A", 10)], "expenses": [item("B", 20)], "saving": saving(1)}
    second = {"incomes": [item("C", 30, "EUR", "YEAR")], "expenses": [], "saving": saving(2, "RUB")}
    saved(user, first)
    points = saved(user, second)
    # One data point per day; only the latest day's point changes.
    assert len({p["id"]["date"] for p in points}) == len(points) <= 2
    check_point(latest(points), user.name, second)


@pytest.mark.quirk
def test_account_saved_without_lists_records_no_statistics(user):
    user.save_account({"saving": saving(100)})
    assert user.statistics(until=bool) == []
    assert user.ok("/accounts/current")["saving"] == saving(100)


@pytest.mark.quirk
def test_account_saved_without_lists_leaves_earlier_statistics(user):
    account = {"incomes": [item("A", 10)], "expenses": [], "saving": saving(1)}
    saved(user, account)
    user.save_account({"saving": saving(999)})
    points = user.statistics(until=lambda ps: dec(latest(ps)["statistics"]["SAVING_AMOUNT"]) != 1)
    check_point(latest(points), user.name, account)


def test_rejected_save_records_nothing(user):
    assert user.put("/accounts/current", json={"incomes": [item("", 1)], "saving": saving()}).status_code == 400
    assert user.ok("/statistics/current") == []


def test_statistics_are_per_user(api):
    a, b = api.new_user(), api.new_user()
    saved(a, {"incomes": [item("A", 1)], "expenses": [], "saving": saving()})
    assert b.ok("/statistics/current") == []
    assert latest(a.ok("/statistics/current"))["id"]["account"] == a.name


def test_demo_statistics_are_readable_and_empty(user):
    assert user.ok("/statistics/demo") == []


def test_users_cannot_read_other_statistics(api, user):
    other = api.new_user()
    assert user.get(f"/statistics/{other.name}").status_code == 403
    assert user.get(f"/statistics/{user.name}").status_code == 403
