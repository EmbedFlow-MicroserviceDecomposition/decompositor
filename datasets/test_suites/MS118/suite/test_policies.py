"""Policy management by staff: policies, the customer directory, and risk factors."""
from datetime import date

import pytest

from conftest import ADMIN, CM, PM, SEED_POLICY, day, iso, money, same_money, unique, years_ago


def check_policy(policy, body):
    assert policy["customer"] == body["customerId"]
    assert policy["policyType"] == body["policyType"]
    assert day(policy["policyPeriod"]["startDate"]) == day(body["policyPeriod"]["startDate"])
    assert day(policy["policyPeriod"]["endDate"]) == day(body["policyPeriod"]["endDate"])
    for field in ("deductible", "policyLimit", "insurancePremium"):
        assert same_money(policy[field], body[field]), field
    assert policy["insuringAgreement"] == body["insuringAgreement"]


def test_seed_policy(client):
    r = client.get(f"{PM}/policies/{SEED_POLICY}")
    assert r.status_code == 200
    p = r.json()
    assert p["customer"] == ADMIN["customerId"]
    assert p["policyType"] == "Health Insurance"
    assert (day(p["policyPeriod"]["startDate"]), day(p["policyPeriod"]["endDate"])) == ("2018-02-05", "2018-02-10")
    assert same_money(p["deductible"], money(1500)) and same_money(p["policyLimit"], money(1000000))
    assert same_money(p["insurancePremium"], money(250))
    assert p["insuringAgreement"] == {"agreementItems": []}


def test_create_policy(api, customer):
    body = api.policy_body(customer.id)
    r = api.c.post(f"{PM}/policies", json=body)
    assert r.status_code == 200
    policy = r.json()
    assert isinstance(policy["policyId"], str) and len(policy["policyId"]) == 10
    assert policy["creationDate"]
    check_policy(policy, body)
    got = api.c.get(f"{PM}/policies/{policy['policyId']}").json()
    check_policy(got, body)


def test_policies_of_a_customer(api, customer):
    a = api.create_policy(customer.id, policyType="Car Insurance")
    b = api.create_policy(customer.id, policyType="Home Insurance")
    r = api.c.get(f"{PM}/customers/{customer.id}/policies")
    assert r.status_code == 200
    assert {p["policyId"] for p in r.json()} == {a["policyId"], b["policyId"]}


def test_new_customer_has_no_policies(api, customer):
    assert api.c.get(f"{PM}/customers/{customer.id}/policies").json() == []


def test_update_policy(api, customer):
    policy = api.create_policy(customer.id)
    body = api.policy_body(customer.id, policyType="Bike Insurance", deductible=money(50),
                           policyPeriod={"startDate": iso(date(2032, 1, 1)), "endDate": iso(date(2033, 6, 30))},
                           insuringAgreement={"agreementItems": []})
    r = api.c.put(f"{PM}/policies/{policy['policyId']}", json=body)
    assert r.status_code == 200
    check_policy(r.json(), body)
    check_policy(api.c.get(f"{PM}/policies/{policy['policyId']}").json(), body)


def test_delete_policy(api, customer):
    policy = api.create_policy(customer.id)
    r = api.c.delete(f"{PM}/policies/{policy['policyId']}")
    assert r.status_code == 204
    assert api.c.get(f"{PM}/policies/{policy['policyId']}").status_code == 404
    assert api.c.get(f"{PM}/customers/{customer.id}/policies").json() == []


@pytest.mark.quirk
def test_deleting_twice_is_still_no_content(api, customer):
    policy = api.create_policy(customer.id)
    api.c.delete(f"{PM}/policies/{policy['policyId']}")
    assert api.c.delete(f"{PM}/policies/{policy['policyId']}").status_code == 204


def test_unknown_policy_is_not_found(api, customer):
    assert api.c.get(f"{PM}/policies/zzzzzzzzzz").status_code == 404
    assert api.c.put(f"{PM}/policies/zzzzzzzzzz", json=api.policy_body(customer.id)).status_code == 404


def test_policy_for_unknown_customer_is_refused(api):
    r = api.c.post(f"{PM}/policies", json=api.policy_body("zzzzzzzzzz"))
    assert r.status_code == 424


@pytest.mark.quirk
@pytest.mark.parametrize("change", [{"deductible": money(1, "XYZ")}, {"policyPeriod": None},
                                    {"insurancePremium": None}])
def test_invalid_policy_is_a_server_error(api, customer, change):
    r = api.c.post(f"{PM}/policies", json=api.policy_body(customer.id, **change))
    assert r.status_code == 500
    assert api.c.get(f"{PM}/customers/{customer.id}/policies").json() == []


@pytest.mark.quirk
def test_negative_amounts_are_accepted(api, customer):
    policy = api.create_policy(customer.id, deductible=money(-10))
    assert same_money(policy["deductible"], money(-10))


def test_policy_list_pages(api, customer):
    for _ in range(3):
        api.create_policy(customer.id)
    first = api.c.get(f"{PM}/policies", params={"limit": 2, "offset": 0}).json()
    second = api.c.get(f"{PM}/policies", params={"limit": 2, "offset": 2}).json()
    assert (first["limit"], first["offset"], second["offset"]) == (2, 0, 2)
    assert len(first["policies"]) == 2
    assert first["size"] == second["size"] >= 4
    assert {p["policyId"] for p in first["policies"]}.isdisjoint({p["policyId"] for p in second["policies"]})


def test_newest_policies_come_first(api, customer):
    newest = api.create_policy(customer.id)
    first = api.c.get(f"{PM}/policies", params={"limit": 1}).json()["policies"][0]
    assert first["policyId"] == newest["policyId"]


def test_default_page_size(client):
    body = client.get(f"{PM}/policies").json()
    assert (body["limit"], body["offset"]) == (10, 0)
    assert len(body["policies"]) == min(10, body["size"])


@pytest.mark.quirk
def test_negative_page_size_is_a_server_error(client):
    assert client.get(f"{PM}/policies", params={"limit": -1}).status_code == 500


def test_policy_can_include_the_customer(api, customer):
    policy = api.create_policy(customer.id)
    for path in (f"{PM}/policies/{policy['policyId']}", f"{PM}/policies"):
        body = api.c.get(path, params={"expand": "customer", "limit": 50}).json()
        item = body if "policyId" in body else next(p for p in body["policies"] if p["policyId"] == policy["policyId"])
        assert item["customer"]["customerId"] == customer.id
        assert item["customer"]["lastname"] == customer.profile["lastname"]
    plain = api.c.get(f"{PM}/policies/{policy['policyId']}").json()
    assert plain["customer"] == customer.id


# customer directory (staff views)

@pytest.mark.parametrize("prefix", [CM, PM])
def test_customer_directory_pages(client, prefix):
    page = client.get(f"{prefix}/customers", params={"limit": 5, "offset": 0}).json()
    nxt = client.get(f"{prefix}/customers", params={"limit": 5, "offset": 5}).json()
    assert (page["filter"], page["limit"], page["offset"]) == ("", 5, 0)
    assert page["size"] >= 50
    assert len(page["customers"]) == 5
    assert {c["customerId"] for c in page["customers"]}.isdisjoint({c["customerId"] for c in nxt["customers"]})
    names = [(c["firstname"], c["lastname"]) for c in page["customers"] + nxt["customers"]]
    assert names == sorted(names)


@pytest.mark.parametrize("prefix", [CM, PM])
def test_customer_directory_filter(api, prefix):
    surname = unique("Zed")
    a = api.customer(lastname=surname)
    b = api.customer(firstname=surname + "x")
    body = api.c.get(f"{prefix}/customers", params={"filter": surname}).json()
    assert body["filter"] == surname
    assert body["size"] == 2
    assert {c["customerId"] for c in body["customers"]} == {a.id, b.id}
    assert api.c.get(f"{prefix}/customers", params={"filter": surname.upper()}).json()["size"] == 0


def test_seed_customer_is_found_by_name(client):
    body = client.get(f"{CM}/customers", params={"filter": "Davenhall"}).json()
    assert [(c["customerId"], c["firstname"], c["lastname"], c["city"]) for c in body["customers"]] == \
           [("ce4btlyluu", "Robbie", "Davenhall", "Muri")]


@pytest.mark.parametrize("prefix", [CM, PM])
def test_unknown_customer_is_not_found_for_staff(client, prefix):
    assert client.get(f"{prefix}/customers/zzzzzzzzzz").status_code == 404


def test_staff_update_customer_profile(api, customer):
    profile = {"firstname": "Renamed", "lastname": customer.profile["lastname"], "birthday": iso(date(1970, 7, 7)),
               "streetAddress": "Seestrasse 5", "postalCode": "8002", "city": "Zurich",
               "email": f"{unique()}@example.org", "phoneNumber": "044 123 45 67"}
    r = api.c.put(f"{CM}/customers/{customer.id}", json=profile)
    assert r.status_code == 200
    for view in (r.json(), api.c.get(f"{PM}/customers/{customer.id}").json(), customer.get(f"/customers/{customer.id}").json()):
        assert {k: view[k] for k in ("firstname", "streetAddress", "postalCode", "city", "email", "phoneNumber")} == \
               {k: profile[k] for k in ("firstname", "streetAddress", "postalCode", "city", "email", "phoneNumber")}
        assert day(view["birthday"]) == "1970-07-07"


def test_staff_update_of_unknown_customer(api):
    profile = {"firstname": "A", "lastname": "B", "streetAddress": "C 1", "postalCode": "8000", "city": "Zurich",
               "email": "a@example.org", "phoneNumber": "044 123 45 67"}
    assert api.c.put(f"{CM}/customers/zzzzzzzzzz", json=profile).status_code in (404, 502)


@pytest.mark.quirk
def test_staff_update_with_invalid_phone_is_a_bad_gateway(api, customer):
    profile = {"firstname": "A", "lastname": "B", "streetAddress": "C 1", "postalCode": "8000", "city": "Zurich",
               "email": "a@example.org", "phoneNumber": "not a number"}
    assert api.c.put(f"{CM}/customers/{customer.id}", json=profile).status_code == 502
    assert api.c.get(f"{CM}/customers/{customer.id}").json()["firstname"] == customer.profile["firstname"]


def test_new_customer_has_an_empty_interaction_log(api, customer):
    r = api.c.get(f"{CM}/interaction-logs/{customer.id}")
    assert r.status_code == 200
    body = r.json()
    assert (body["customerId"], body["interactions"], body["numberOfUnacknowledgedInteractions"]) == (customer.id, [], 0)


def test_acknowledging_without_interactions_is_not_found(api, customer):
    r = api.c.patch(f"{CM}/interaction-logs/{customer.id}", json={"lastAcknowledgedInteractionId": "x"})
    assert r.status_code == 404


def test_notifications_list(client):
    r = client.get(f"{CM}/notifications")
    assert r.status_code == 200
    assert isinstance(r.json(), list)


# risk factor

@pytest.mark.parametrize("age,group", [(20, 40), (30, 20), (45, 50), (55, 60), (65, 70), (80, 90), (95, 100)])
@pytest.mark.parametrize("postal,locality", [("8640", 80), ("1200", 80), ("5630", 10), ("3000", 30), ("abcd", 0)])
def test_risk_factor(client, age, group, postal, locality):
    r = client.post(f"{PM}/riskfactor/compute", json={"birthday": iso(years_ago(age)), "postalCode": postal})
    assert r.status_code == 200
    assert r.json() == {"riskFactor": (group + locality) // 2}


@pytest.mark.parametrize("age,group", [(25, 40), (26, 20), (40, 20), (41, 50), (90, 90), (91, 100)])
def test_risk_factor_age_boundaries(client, age, group):
    r = client.post(f"{PM}/riskfactor/compute", json={"birthday": iso(years_ago(age, extra_days=10)), "postalCode": "3000"})
    assert r.json() == {"riskFactor": (group + 30) // 2}


@pytest.mark.quirk
def test_risk_factor_without_birthday_is_a_server_error(client):
    assert client.post(f"{PM}/riskfactor/compute", json={"postalCode": "8000"}).status_code == 500


# destructive

@pytest.mark.destructive
def test_policy_without_type_breaks_policy_lists(api, customer):
    body = api.policy_body(customer.id)
    del body["policyType"]
    assert api.c.post(f"{PM}/policies", json=body).status_code == 200
    assert api.c.get(f"{PM}/customers/{customer.id}/policies").status_code == 500
    assert api.c.get(f"{PM}/policies", params={"limit": 1000}).status_code == 500
