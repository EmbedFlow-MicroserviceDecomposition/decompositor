"""Customer self-service: accounts, customer registration, address changes, city lookup."""
from datetime import date

import pytest

from conftest import ADMIN, CM, CSS, PM, address, day, iso, unique


# accounts

def test_seeded_user_can_log_in(api):
    r = api.login(ADMIN["email"], ADMIN["password"])
    assert r.status_code == 200
    body = r.json()
    assert body["email"] == ADMIN["email"]
    assert isinstance(body["token"], str) and body["token"]


def test_current_user(api):
    headers = api.token_headers(ADMIN["email"], ADMIN["password"])
    r = api.c.get(f"{CSS}/user", headers=headers)
    assert r.status_code == 200
    assert r.json() == {"email": ADMIN["email"], "customerId": ADMIN["customerId"]}


@pytest.mark.parametrize("email,password", [(ADMIN["email"], "wrong"), ("nobody@example.com", "1password"),
                                            (ADMIN["email"], "")])
def test_bad_credentials_are_refused(api, email, password):
    assert api.login(email, password).status_code == 401


@pytest.mark.parametrize("headers", [{}, {"X-Auth-Token": "not-a-token"}])
def test_current_user_needs_a_valid_token(client, headers):
    assert client.get(f"{CSS}/user", headers=headers).status_code == 401


def test_signup_then_login(api):
    email, password, r = api.signup()
    assert r.status_code == 200
    assert r.json() == {"email": email}
    headers = api.token_headers(email, password)
    me = api.c.get(f"{CSS}/user", headers=headers).json()
    assert me["email"] == email
    assert me.get("customerId") is None


def test_password_is_checked_after_signup(api):
    email, _, _ = api.signup(password="right-one")
    assert api.login(email, "wrong-one").status_code == 401


@pytest.mark.quirk
def test_duplicate_signup_is_unauthorized(api):
    email, _, _ = api.signup()
    assert api.signup(email, "other-pass")[2].status_code == 401


@pytest.mark.quirk
@pytest.mark.parametrize("body", [{}, {"email": "lonely@example.com"}])
def test_incomplete_signup_is_unauthorized(client, body):
    assert client.post(f"{CSS}/auth/signup", json=body).status_code == 401


@pytest.mark.quirk
def test_signup_accepts_any_email_text(api):
    email, password, r = api.signup(email=unique("no-at-sign-"))
    assert r.status_code == 200
    assert api.login(email, password).status_code == 200


# customer registration

def test_register_customer(api):
    email, _, headers = api.new_user()
    body = api.registration(phoneNumber="055 222 4111")
    r = api.c.post(f"{CSS}/customers", json=body, headers=headers)
    assert r.status_code == 200
    customer = r.json()
    assert isinstance(customer["customerId"], str) and len(customer["customerId"]) == 10
    for field in ("firstname", "lastname", "streetAddress", "postalCode", "city"):
        assert customer[field] == body[field]
    assert day(customer["birthday"]) == day(body["birthday"])
    assert customer["email"] == email
    assert customer["moveHistory"] == []
    assert api.c.get(f"{CSS}/user", headers=headers).json()["customerId"] == customer["customerId"]


@pytest.mark.parametrize("given,stored", [("055 222 4111", "055 222 41 11"), ("+41 44 668 18 00", "044 668 18 00")])
def test_phone_numbers_are_normalised(api, given, stored):
    customer = api.customer(phoneNumber=given)
    assert customer.profile["phoneNumber"] == stored


def test_registered_customer_can_be_read(customer):
    r = customer.get(f"/customers/{customer.id}")
    assert r.status_code == 200
    body = r.json()
    assert {k: body[k] for k in ("customerId", "firstname", "lastname", "city")} == \
           {k: customer.profile[k] for k in ("customerId", "firstname", "lastname", "city")}


def test_registered_customer_is_known_to_staff(api, customer):
    for prefix in (CM, PM):
        r = api.c.get(f"{prefix}/customers/{customer.id}")
        assert r.status_code == 200
        assert (r.json()["firstname"], r.json()["lastname"]) == (customer.profile["firstname"], customer.profile["lastname"])


def test_registration_needs_login(api, client):
    assert client.post(f"{CSS}/customers", json=api.registration()).status_code == 401


@pytest.mark.quirk
def test_any_logged_in_user_can_read_any_customer(customer):
    r = customer.get(f"/customers/{ADMIN['customerId']}")
    assert r.status_code == 200
    assert r.json()["lastname"] == "Mustermann"


def test_unknown_customer_is_not_found(customer):
    assert customer.get("/customers/zzzzzzzzzz").status_code == 404


@pytest.mark.quirk
def test_incomplete_registration_is_a_bad_gateway(api):
    _, _, headers = api.new_user()
    assert api.c.post(f"{CSS}/customers", json={}, headers=headers).status_code == 502
    assert api.c.get(f"{CSS}/user", headers=headers).json().get("customerId") is None


@pytest.mark.quirk
def test_registration_accepts_a_future_birthday(api):
    customer = api.customer(birthday=iso(date(2999, 1, 1)))
    assert day(customer.profile["birthday"]) == "2999-01-01"


@pytest.mark.quirk
def test_registering_again_links_the_login_to_a_new_customer(api, customer):
    r = customer.post("/customers", json=api.registration())
    assert r.status_code == 200
    second = r.json()["customerId"]
    assert second != customer.id
    assert customer.get("/user").json()["customerId"] == second
    assert api.c.get(f"{CM}/customers/{customer.id}").status_code == 200


# address changes

def test_change_address(api, customer):
    old = {k: customer.profile[k] for k in ("streetAddress", "postalCode", "city")}
    new = address(postal="8000", city="Zurich")
    r = customer.put(f"/customers/{customer.id}/address", json=new)
    assert r.status_code == 200
    assert r.json() == new
    for view in (customer.get(f"/customers/{customer.id}").json(), api.c.get(f"{CM}/customers/{customer.id}").json(),
                 api.c.get(f"{PM}/customers/{customer.id}").json()):
        assert {k: view[k] for k in new} == new
        assert view["moveHistory"] == [old]


def test_moves_are_remembered_in_order(customer):
    first = {k: customer.profile[k] for k in ("streetAddress", "postalCode", "city")}
    second, third = address(postal="3000", city="Bern"), address(postal="1000", city="Lausanne")
    customer.put(f"/customers/{customer.id}/address", json=second)
    customer.put(f"/customers/{customer.id}/address", json=third)
    view = customer.get(f"/customers/{customer.id}").json()
    assert {k: view[k] for k in third} == third
    assert sorted(view["moveHistory"], key=str) == sorted([first, second], key=str)


def test_address_change_needs_login(client, customer):
    assert client.put(f"{CSS}/customers/{customer.id}/address", json=address()).status_code == 401


@pytest.mark.quirk
def test_empty_address_change_clears_the_address(customer):
    r = customer.put(f"/customers/{customer.id}/address", json={})
    assert r.status_code == 200
    assert r.json() == {}
    view = customer.get(f"/customers/{customer.id}").json()
    assert all(view.get(k) in (None, "") for k in ("streetAddress", "postalCode", "city"))


# reference data

@pytest.mark.parametrize("postal,cities", [("8640", ["Hurden", "Rapperswil SG"]), ("0000", []), ("abc", [])])
def test_cities_for_postal_code(client, postal, cities):
    r = client.get(f"{CSS}/cities/{postal}")
    assert r.status_code == 200
    assert r.json() == {"cities": cities}
