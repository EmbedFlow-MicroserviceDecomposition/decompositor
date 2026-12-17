"""Customer: storefront profile, guest users and backoffice customer management."""
import pytest

from conftest import TOKEN_HOST, TOKEN_URL, CLIENT_ID, Client, fetch_token, unique

CUSTOMERS = "/customer/backoffice/customers"
PROFILE = "/customer/storefront/customer/profile"


def new_body(**fields):
    name = unique("cust")
    body = {"username": name, "email": f"{name}@example.com", "firstName": "Ada", "lastName": "Lovelace",
            "password": "Passw0rd!", "role": "CUSTOMER"}
    body.update(fields)
    return body


def login_status(http, username, password):
    r = http.post(TOKEN_URL, headers={"Host": TOKEN_HOST},
                  data={"grant_type": "password", "client_id": CLIENT_ID, "username": username, "password": password})
    return r.status_code


def test_customer_reads_own_profile(customer):
    profile = customer.ok(PROFILE)
    assert profile["username"] == customer.username
    assert profile["email"] == customer.profile["email"]
    assert profile["firstName"] == "Test"
    assert profile["lastName"] == customer.username
    assert isinstance(profile["id"], str) and profile["id"]


def test_profile_requires_login(anonymous):
    assert anonymous.get(PROFILE).status_code == 401


def test_create_customer_returns_profile_and_login_works(admin, http):
    body = new_body(firstName="Grace", lastName="Hopper")
    r = admin.post(CUSTOMERS, json=body)
    assert r.status_code == 201
    created = r.json()
    assert created["username"] == body["username"]
    assert created["email"] == body["email"]
    assert created["firstName"] == "Grace"
    assert created["lastName"] == "Hopper"
    me = Client(http, fetch_token(http, body["username"], body["password"]))
    profile = me.ok(PROFILE)
    assert (profile["username"], profile["email"], profile["firstName"], profile["lastName"]) == \
        (body["username"], body["email"], "Grace", "Hopper")


def test_created_customer_cannot_log_in_with_wrong_password(admin, http):
    body = new_body()
    assert admin.post(CUSTOMERS, json=body).status_code == 201
    assert login_status(http, body["username"], "wrong-password") == 401


@pytest.mark.quirk
def test_create_customer_response_has_no_id(admin):
    r = admin.post(CUSTOMERS, json=new_body())
    assert r.status_code == 201
    assert r.json()["id"] is None


def test_create_customer_duplicate_username_or_email_is_rejected(admin, customer):
    assert admin.post(CUSTOMERS, json=new_body(username=customer.username)).status_code == 400
    assert admin.post(CUSTOMERS, json=new_body(email=customer.profile["email"])).status_code == 400


def test_create_customer_validation(admin, http):
    for override in ({"email": "not-an-email"}, {"username": ""}, {"email": ""}, {"firstName": ""},
                     {"lastName": " "}, {"password": ""}, {"role": ""}):
        body = new_body(**override)
        assert admin.post(CUSTOMERS, json=body).status_code == 400, override
        if body["username"]:
            assert login_status(http, body["username"], body["password"] or "x") != 200


def test_customer_management_requires_admin(anonymous, customer):
    assert anonymous.get(CUSTOMERS).status_code == 401
    assert customer.get(CUSTOMERS).status_code == 403
    assert customer.post(CUSTOMERS, json=new_body()).status_code == 403
    assert customer.get(f"{CUSTOMERS}/{customer.profile['email']}").status_code == 403
    me = customer.ok(PROFILE)["id"]
    assert customer.get(f"{CUSTOMERS}/profile/{me}").status_code == 403
    assert customer.put(f"{CUSTOMERS}/profile/{me}",
                        json={"firstName": "X", "lastName": "Y", "email": customer.profile["email"]}).status_code == 403
    assert customer.delete(f"{CUSTOMERS}/profile/{me}").status_code == 403
    assert customer.ok(PROFILE)["firstName"] == "Test"


def test_admin_gets_customer_profile_by_id(admin, customer):
    me = customer.ok(PROFILE)
    assert admin.ok(f"{CUSTOMERS}/profile/{me['id']}") == me


def test_admin_updates_customer_profile(admin, customer):
    me = customer.ok(PROFILE)
    new_email = f"new-{customer.profile['email']}"
    r = admin.put(f"{CUSTOMERS}/profile/{me['id']}", json={"firstName": "Alan", "lastName": "Turing", "email": new_email})
    assert r.status_code == 204
    expected = {"id": me["id"], "username": customer.username, "email": new_email,
                "firstName": "Alan", "lastName": "Turing"}
    assert admin.ok(f"{CUSTOMERS}/profile/{me['id']}") == expected
    assert customer.ok(PROFILE) == expected


def test_admin_deletes_customer_disables_login(admin, http, customer):
    me = customer.ok(PROFILE)
    assert admin.delete(f"{CUSTOMERS}/profile/{me['id']}").status_code == 204
    assert login_status(http, customer.username, customer.password) == 400


@pytest.mark.quirk
def test_deleted_customer_profile_is_still_readable(admin, customer):
    me = customer.ok(PROFILE)
    assert admin.delete(f"{CUSTOMERS}/profile/{me['id']}").status_code == 204
    assert admin.ok(f"{CUSTOMERS}/profile/{me['id']}") == me


@pytest.mark.quirk
def test_unknown_customer_id_gives_server_error(admin):
    missing = "00000000-0000-0000-0000-000000000000"
    assert admin.get(f"{CUSTOMERS}/profile/{missing}").status_code == 500
    assert admin.put(f"{CUSTOMERS}/profile/{missing}",
                     json={"firstName": "a", "lastName": "b", "email": "a@example.com"}).status_code == 500
    assert admin.delete(f"{CUSTOMERS}/profile/{missing}").status_code == 500


def test_find_customer_by_email_when_username_is_the_email(admin, shop):
    email = f"{unique('mail')}@example.com"
    c = shop.new_customer(username=email, email=email, firstName="Mary", lastName="Shelley")
    found = admin.ok(f"{CUSTOMERS}/{email}")
    assert found["username"] == email
    assert found["email"] == email
    assert found["firstName"] == "Mary"
    assert found["lastName"] == "Shelley"
    assert found["id"] == c.ok(PROFILE)["id"]
    assert admin.ok(f"{CUSTOMERS}/{email.upper()}")["id"] == found["id"]


@pytest.mark.quirk
def test_find_customer_by_email_only_matches_username(admin, customer):
    assert admin.get(f"{CUSTOMERS}/{customer.profile['email']}").status_code == 404


def test_find_customer_by_email_errors(admin):
    assert admin.get(f"{CUSTOMERS}/nobody-{unique()}@example.com").status_code == 404
    assert admin.get(f"{CUSTOMERS}/not-an-email").status_code == 400


def test_customer_list_page_shape(admin):
    page = admin.ok(CUSTOMERS)
    assert set(page) == {"totalUser", "customers", "totalPage"}
    assert 1 <= len(page["customers"]) <= 10
    for c in page["customers"]:
        assert {"id", "username", "email", "firstName", "lastName", "createdTimestamp"} <= set(c)
    assert admin.ok(CUSTOMERS, params={"pageNo": 100000}) == {"totalUser": 0, "customers": [], "totalPage": 0}


@pytest.mark.quirk
def test_customer_list_totals_describe_only_the_current_page(admin):
    page = admin.ok(CUSTOMERS, params={"pageNo": 0})
    assert page["totalUser"] == len(page["customers"])
    assert page["totalPage"] == 1


def test_guest_user_can_log_in(customer, http):
    r = customer.post("/customer/storefront/customer/guest-user")
    assert r.status_code == 200
    guest = r.json()
    assert guest["password"] == "GUEST"
    assert guest["email"].endswith("_guest@yas.com")
    token = fetch_token(http, guest["email"], guest["password"])
    profile = Client(http, token).ok(PROFILE)
    assert profile["id"] == guest["userId"]
    assert profile["email"] == guest["email"].lower()
    assert profile["firstName"] == "GUEST"


@pytest.mark.quirk
def test_guest_user_creation_requires_customer_login(anonymous):
    assert anonymous.post("/customer/storefront/customer/guest-user").status_code == 403
