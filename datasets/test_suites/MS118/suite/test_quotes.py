"""The insurance quote workflow between a customer (self-service) and staff (policy management).

Changes made on one side reach the other side asynchronously; tests poll for them.
"""
import time
from datetime import date, datetime, timedelta, timezone

import pytest

from conftest import (EXPIRY_TIMEOUT, PM, day, iso, money, quietly, same_money, settle, statuses)


def both_sides(api, customer, qid, last_status, timeout=None):
    """Wait until both the customer and staff see last_status; return (customer view, staff view)."""
    mine = settle(lambda: customer.quote(qid), lambda q: statuses(q)[-1] == last_status, timeout)
    staff = settle(lambda: api.pm_quote(qid), lambda q: statuses(q)[-1] == last_status, timeout)
    assert statuses(mine)[-1] == last_status, f"customer view: {statuses(mine)}"
    assert statuses(staff)[-1] == last_status, f"staff view: {statuses(staff)}"
    return mine, staff


def accepted(api, customer, qid):
    """After the customer accepts: staff reach POLICY_CREATED. In the original, the customer's own view
    misses the policy-created event about one time in eight (a race between its own commit and the
    reply), so it ends in POLICY_CREATED or stays at QUOTE_ACCEPTED."""
    staff = settle(lambda: api.pm_quote(qid), lambda q: statuses(q)[-1] == "POLICY_CREATED")
    assert statuses(staff) == ["REQUEST_SUBMITTED", "QUOTE_RECEIVED", "QUOTE_ACCEPTED", "POLICY_CREATED"], \
        f"staff view: {statuses(staff)}"
    mine = settle(lambda: customer.quote(qid), lambda q: statuses(q)[-1] == "POLICY_CREATED")
    assert statuses(mine) in (statuses(staff), statuses(staff)[:3]), f"customer view: {statuses(mine)}"
    return mine, staff


def quoted(api, customer, **options):
    q = customer.request_quote(**options)
    seen = settle(lambda: api.c.get(f"{PM}/insurance-quote-requests/{q['id']}").status_code, lambda s: s == 200)
    assert seen == 200, f"request not visible to staff: {seen}"
    r = api.respond(q["id"])
    assert r.status_code == 200, f"staff response: {r.status_code}"
    both_sides(api, customer, q["id"], "QUOTE_RECEIVED")
    return q


def test_customer_requests_a_quote(customer):
    q = customer.request_quote("Life Insurance", date(2030, 3, 1), money(1500))
    assert isinstance(q["id"], int)
    assert statuses(q) == ["REQUEST_SUBMITTED"]
    assert q["customerInfo"] == customer.info()
    options = q["insuranceOptions"]
    assert (day(options["startDate"]), options["insuranceType"]) == ("2030-03-01", "Life Insurance")
    assert same_money(options["deductible"], money(1500))
    assert q.get("insuranceQuote") is None


def test_request_is_listed_for_the_customer(customer):
    a, b = customer.request_quote(), customer.request_quote("Car Insurance")
    r = customer.get(f"/customers/{customer.id}/insurance-quote-requests")
    assert r.status_code == 200
    assert {q["id"] for q in r.json()} == {a["id"], b["id"]}


def test_staff_see_the_request(api, customer):
    q = customer.request_quote("Travel Insurance")
    staff = settle(lambda: api.c.get(f"{PM}/insurance-quote-requests/{q['id']}"), lambda r: r.status_code == 200).json()
    assert statuses(staff) == ["REQUEST_SUBMITTED"]
    assert staff["customerInfo"] == customer.info()
    assert staff["insuranceOptions"]["insuranceType"] == "Travel Insurance"
    assert day(staff["insuranceOptions"]["startDate"]) == "2030-01-01"
    assert same_money(staff["insuranceOptions"]["deductible"], money(1000))
    listed = api.c.get(f"{PM}/insurance-quote-requests").json()
    assert q["id"] in {x["id"] for x in listed}


def test_staff_quote_reaches_the_customer(api, customer):
    q = customer.request_quote()
    settle(lambda: api.c.get(f"{PM}/insurance-quote-requests/{q['id']}").status_code, lambda s: s == 200)
    r = api.respond(q["id"], expires=date(2031, 6, 30), premium=money(320), limit=money(250000))
    assert r.status_code == 200
    assert statuses(r.json()) == ["REQUEST_SUBMITTED", "QUOTE_RECEIVED"]
    mine, _ = both_sides(api, customer, q["id"], "QUOTE_RECEIVED")
    quote = mine["insuranceQuote"]
    assert day(quote["expirationDate"]) == "2031-06-30"
    assert same_money(quote["insurancePremium"], money(320))
    assert same_money(quote["policyLimit"], money(250000))


def test_accepting_a_quote_creates_a_policy(api, customer):
    q = customer.request_quote("Life Insurance", date(2030, 2, 1), money(800))
    settle(lambda: api.c.get(f"{PM}/insurance-quote-requests/{q['id']}").status_code, lambda s: s == 200)
    api.respond(q["id"], expires=date(2031, 2, 1), premium=money(120), limit=money(50000))
    both_sides(api, customer, q["id"], "QUOTE_RECEIVED")
    r = customer.decide(q["id"], "QUOTE_ACCEPTED")
    assert r.status_code == 200
    _, staff = accepted(api, customer, q["id"])
    policies = settle(lambda: api.c.get(f"{PM}/customers/{customer.id}/policies").json(), bool)
    assert len(policies) == 1
    policy = policies[0]
    assert policy["customer"] == customer.id
    assert policy["policyType"] == "Life Insurance"
    assert day(policy["policyPeriod"]["startDate"]) == "2030-02-01"
    assert day(policy["policyPeriod"]["endDate"]) == "2031-02-01"
    assert same_money(policy["deductible"], money(800))
    assert same_money(policy["insurancePremium"], money(120))
    assert same_money(policy["policyLimit"], money(50000))
    assert staff.get("policyId") == policy["policyId"]
    assert api.c.get(f"{PM}/policies/{policy['policyId']}").status_code == 200


@pytest.mark.quirk
def test_customer_view_does_not_show_the_policy_id(api, customer):
    q = quoted(api, customer)
    customer.decide(q["id"], "QUOTE_ACCEPTED")
    mine, _ = accepted(api, customer, q["id"])
    assert mine.get("policyId") is None


def test_customer_rejects_the_quote(api, customer):
    q = quoted(api, customer)
    r = customer.decide(q["id"], "QUOTE_REJECTED")
    assert r.status_code == 200
    mine, staff = both_sides(api, customer, q["id"], "QUOTE_REJECTED")
    assert statuses(staff) == ["REQUEST_SUBMITTED", "QUOTE_RECEIVED", "QUOTE_REJECTED"]
    assert quietly(lambda: api.c.get(f"{PM}/customers/{customer.id}/policies").json()) == []


def test_staff_reject_the_request(api, customer):
    q = customer.request_quote()
    settle(lambda: api.c.get(f"{PM}/insurance-quote-requests/{q['id']}").status_code, lambda s: s == 200)
    r = api.respond(q["id"], status="REQUEST_REJECTED")
    assert r.status_code == 200
    mine, _ = both_sides(api, customer, q["id"], "REQUEST_REJECTED")
    assert statuses(mine) == ["REQUEST_SUBMITTED", "REQUEST_REJECTED"]
    assert mine.get("insuranceQuote") is None


@pytest.mark.quirk
def test_quote_after_rejection_is_a_server_error(api, customer):
    q = customer.request_quote()
    settle(lambda: api.c.get(f"{PM}/insurance-quote-requests/{q['id']}").status_code, lambda s: s == 200)
    api.respond(q["id"], status="REQUEST_REJECTED")
    assert api.respond(q["id"]).status_code == 500
    assert statuses(api.pm_quote(q["id"])) == ["REQUEST_SUBMITTED", "REQUEST_REJECTED"]


@pytest.mark.quirk
def test_customer_cannot_accept_before_a_quote(api, customer):
    q = customer.request_quote()
    assert customer.decide(q["id"], "QUOTE_ACCEPTED").status_code == 500
    assert statuses(customer.quote(q["id"])) == ["REQUEST_SUBMITTED"]


@pytest.mark.quirk
@pytest.mark.parametrize("first,then", [("QUOTE_REJECTED", "QUOTE_ACCEPTED"), ("QUOTE_ACCEPTED", "QUOTE_REJECTED")])
def test_decision_cannot_be_changed(api, customer, first, then):
    q = quoted(api, customer)
    customer.decide(q["id"], first)
    if first == "QUOTE_REJECTED":
        before, _ = both_sides(api, customer, q["id"], "QUOTE_REJECTED")
    else:
        before, _ = accepted(api, customer, q["id"])
    assert customer.decide(q["id"], then).status_code == 500
    assert statuses(quietly(lambda: customer.quote(q["id"]))) == statuses(before)


@pytest.mark.quirk
def test_unknown_customer_decision_is_ignored(api, customer):
    q = quoted(api, customer)
    r = customer.decide(q["id"], "MAYBE_LATER")
    assert r.status_code == 200
    assert statuses(quietly(lambda: customer.quote(q["id"]))) == ["REQUEST_SUBMITTED", "QUOTE_RECEIVED"]


@pytest.mark.quirk
def test_unknown_staff_response_is_ignored(api, customer):
    q = customer.request_quote()
    settle(lambda: api.c.get(f"{PM}/insurance-quote-requests/{q['id']}").status_code, lambda s: s == 200)
    assert api.respond(q["id"], status="PENDING_REVIEW").status_code == 200
    assert statuses(api.pm_quote(q["id"])) == ["REQUEST_SUBMITTED"]


@pytest.mark.quirk
def test_quote_without_amounts_is_a_server_error(api, customer):
    q = customer.request_quote()
    settle(lambda: api.c.get(f"{PM}/insurance-quote-requests/{q['id']}").status_code, lambda s: s == 200)
    r = api.c.patch(f"{PM}/insurance-quote-requests/{q['id']}", json={"status": "QUOTE_RECEIVED"})
    assert r.status_code == 500
    assert statuses(api.pm_quote(q["id"])) == ["REQUEST_SUBMITTED"]


def test_other_customers_cannot_see_or_decide(api, customer):
    q = quoted(api, customer)
    other = api.customer()
    assert other.get(f"/insurance-quote-requests/{q['id']}").status_code == 401
    assert other.decide(q["id"], "QUOTE_ACCEPTED").status_code == 401
    assert statuses(customer.quote(q["id"]))[-1] == "QUOTE_RECEIVED"


def test_customer_cannot_request_for_someone_else(api, customer):
    other = api.customer()
    body = {"customerInfo": customer.info(),
            "insuranceOptions": {"startDate": iso(date(2030, 1, 1)), "insuranceType": "Home Insurance",
                                 "deductible": money(100)}}
    assert other.post("/insurance-quote-requests", json=body).status_code == 401
    assert customer.get(f"/customers/{customer.id}/insurance-quote-requests").json() == []


def test_quote_requests_need_login(client, customer):
    q = customer.request_quote()
    assert client.get(f"/customer-self-service/insurance-quote-requests/{q['id']}").status_code == 401
    assert client.patch(f"/customer-self-service/insurance-quote-requests/{q['id']}",
                        json={"status": "QUOTE_ACCEPTED"}).status_code == 401


@pytest.mark.quirk
def test_incomplete_quote_request_is_a_server_error(customer):
    assert customer.post("/insurance-quote-requests", json={}).status_code == 500


@pytest.mark.parametrize("side", ["customer", "staff"])
def test_unknown_quote_request_is_not_found(api, customer, side):
    if side == "customer":
        assert customer.get("/insurance-quote-requests/999999").status_code == 404
    else:
        assert api.c.get(f"{PM}/insurance-quote-requests/999999").status_code == 404


def test_quote_expires(api, customer):
    q = customer.request_quote()
    settle(lambda: api.c.get(f"{PM}/insurance-quote-requests/{q['id']}").status_code, lambda s: s == 200)
    soon = datetime.now(timezone.utc) + timedelta(seconds=5)
    assert api.respond(q["id"], expires=soon).status_code == 200
    mine, staff = both_sides(api, customer, q["id"], "QUOTE_EXPIRED", timeout=EXPIRY_TIMEOUT)
    assert statuses(mine) == ["REQUEST_SUBMITTED", "QUOTE_RECEIVED", "QUOTE_EXPIRED"]
    assert statuses(staff) == statuses(mine)
    # An expired quote can no longer be accepted.
    assert customer.decide(q["id"], "QUOTE_ACCEPTED").status_code == 500
    assert quietly(lambda: api.c.get(f"{PM}/customers/{customer.id}/policies").json()) == []


def test_quote_with_far_expiry_does_not_expire(api, customer):
    q = quoted(api, customer)
    time.sleep(2)
    assert statuses(customer.quote(q["id"]))[-1] == "QUOTE_RECEIVED"
