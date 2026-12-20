import pytest

from conftest import unique, unused_customer_id

SEED = [(1, 1, "111111"), (2, 2, "222222"), (3, 3, "333333"), (4, 4, "444444"),
        (5, 1, "555555"), (6, 2, "666666"), (7, 2, "777777")]


def as_record(row):
    return dict(zip(("id", "customerId", "number"), row))


# ---- list -----------------------------------------------------------------

def test_list_contains_seed_accounts(api):
    listing = api.accounts.list()
    for row in SEED:
        assert as_record(row) in listing


def test_list_accepts_trailing_slash(api):
    r = api.accounts.get("/")
    assert r.status_code == 200
    assert as_record(SEED[0]) in r.json()


# ---- get by id ------------------------------------------------------------

@pytest.mark.parametrize("row", SEED)
def test_get_seed_account_by_id(api, row):
    r = api.accounts.get(f"/{row[0]}")
    assert r.status_code == 200
    assert r.json() == as_record(row)


@pytest.mark.parametrize("value", ["0", "-1", "2147483647"])
def test_get_missing_id_is_404(api, value):
    assert api.accounts.get(f"/{value}").status_code == 404


@pytest.mark.parametrize("value", ["abc", "2147483648"])
def test_get_non_integer_id_is_400(api, value):
    assert api.accounts.get(f"/{value}").status_code == 400


# ---- get by number --------------------------------------------------------

def test_get_by_number(api):
    r = api.accounts.get("/number/555555")
    assert r.status_code == 200
    assert r.json() == as_record(SEED[4])


def test_get_by_unknown_number_is_404(api):
    assert api.accounts.get(f"/number/{unique('none')}").status_code == 404


def test_number_match_is_exact_not_prefix(api):
    a = api.new_account()
    assert api.accounts.get(f"/number/{a['number'][:-1]}").status_code == 404
    assert api.accounts.get(f"/number/{a['number'].upper()}").status_code == 404


@pytest.mark.quirk
def test_number_text_after_a_dot_is_ignored(api):
    r = api.accounts.get("/number/111111.anything")
    assert r.status_code == 200
    assert r.json() == as_record(SEED[0])


# ---- accounts of a customer -----------------------------------------------

def test_accounts_of_seed_customer(api):
    r = api.accounts.get("/customer/1")
    assert r.status_code == 200
    body = r.json()
    assert as_record(SEED[0]) in body and as_record(SEED[4]) in body
    assert all(a["customerId"] == 1 for a in body)


def test_accounts_of_unknown_customer_is_empty_list(api):
    r = api.accounts.get(f"/customer/{unused_customer_id()}")
    assert r.status_code == 200
    assert r.json() == []


def test_accounts_of_customer_non_integer_is_400(api):
    assert api.accounts.get("/customer/abc").status_code == 400


# ---- create ---------------------------------------------------------------

def test_create_then_read_everywhere(api):
    cid, number = unused_customer_id(), unique("acc")
    created = api.new_account(customerId=cid, number=number)
    assert isinstance(created["id"], int)
    assert created == {"id": created["id"], "customerId": cid, "number": number}
    assert api.accounts.get(f"/{created['id']}").json() == created
    assert api.accounts.get(f"/number/{number}").json() == created
    assert api.accounts.get(f"/customer/{cid}").json() == [created]
    assert created in api.accounts.list()


def test_create_with_explicit_null_id(api):
    assert isinstance(api.new_account(id=None)["id"], int)


@pytest.mark.parametrize("supplied", [1, 0, 999999])
def test_create_with_id_returns_empty_200_and_stores_nothing(api, supplied):
    number = unique("acc")
    r = api.accounts.post(json={"id": supplied, "customerId": 1, "number": number})
    assert r.status_code == 200
    assert r.content == b""
    assert api.accounts.get(f"/number/{number}").status_code == 404


def test_create_ignores_unknown_fields(api):
    created = api.new_account(balance=10)
    assert set(created) == {"id", "customerId", "number"}


def test_create_coerces_scalar_types(api):
    cid = unused_customer_id()
    created = api.new_account(customerId=str(cid), number=cid)
    assert created["customerId"] == cid
    assert created["number"] == str(cid)


@pytest.mark.parametrize("number", ["", "x" * 2000, "zażółć-€ 1"])
def test_create_accepts_any_number_string(api, number):
    created = api.new_account(number=number)
    assert created["number"] == number
    assert api.accounts.get(f"/{created['id']}").json() == created


def test_duplicate_numbers_are_accepted_and_lookup_returns_the_first(api):
    number = unique("acc")
    first = api.new_account(number=number)
    second = api.new_account(number=number)
    assert first["id"] != second["id"]
    assert api.accounts.get(f"/number/{number}").json() == first


@pytest.mark.parametrize("body", [
    b"", b"{not json", b"[]", b'"text"', b'{"customerId":"abc"}', b'{"id":"abc"}',
])
def test_create_with_bad_body_is_400(api, body):
    r = api.accounts.post(content=body, headers={"Content-Type": "application/json"})
    assert r.status_code == 400


def test_create_with_wrong_content_type_is_415(api):
    r = api.accounts.post(content=b"hello", headers={"Content-Type": "text/plain"})
    assert r.status_code == 415


@pytest.mark.quirk
def test_create_empty_object_breaks_lookup_of_unknown_numbers(api):
    """No validation: a record with a null number makes number search fail."""
    created = api.create_raw(api.accounts, {})
    assert created["customerId"] is None and created["number"] is None
    assert api.accounts.get(f"/number/{unique('none')}").status_code == 500
    assert api.accounts.get("/number/111111").status_code == 200
    api.cleanup()
    assert api.accounts.get(f"/number/{unique('none')}").status_code == 404


# ---- delete ---------------------------------------------------------------

def test_delete_removes_account(api):
    a = api.new_account()
    r = api.accounts.delete(f"/{a['id']}")
    assert r.status_code == 200
    assert r.json() is True
    assert api.accounts.get(f"/number/{a['number']}").status_code == 404
    assert api.accounts.get(f"/customer/{a['customerId']}").json() == []


def test_delete_twice_returns_false(api):
    a = api.new_account()
    assert api.accounts.delete(f"/{a['id']}").json() is True
    r = api.accounts.delete(f"/{a['id']}")
    assert r.status_code == 200
    assert r.json() is False


@pytest.mark.parametrize("value", ["0", "-1", "2147483647"])
def test_delete_missing_returns_false(api, value):
    r = api.accounts.delete(f"/{value}")
    assert r.status_code == 200
    assert r.json() is False


def test_delete_non_integer_is_400(api):
    assert api.accounts.delete("/abc").status_code == 400


@pytest.mark.quirk
def test_id_is_reused_after_deleting_an_older_account(api):
    """Id is derived from the record count, so two live accounts can share one."""
    older = api.new_account()
    newer = api.new_account()
    assert api.accounts.delete(f"/{older['id']}").json() is True
    third = api.new_account()
    assert third["id"] == newer["id"]
    assert api.accounts.get(f"/{third['id']}").json() == newer


# ---- unsupported ----------------------------------------------------------

@pytest.mark.parametrize("method,path", [
    ("PUT", "/1"), ("POST", "/1"), ("PUT", ""), ("DELETE", ""),
])
def test_unsupported_method_is_405(api, method, path):
    assert api.accounts.request(method, path, json={}).status_code == 405


def test_unknown_path_is_404(api):
    assert api.accounts.get("/no/such/path").status_code == 404
