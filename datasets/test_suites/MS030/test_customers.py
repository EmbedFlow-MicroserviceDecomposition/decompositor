import pytest

from conftest import unique, unused_customer_id

SEED = [(1, "12345", "Adam Kowalski"), (2, "12346", "Anna Malinowska"),
        (3, "12347", "Paweł Michalski"), (4, "12348", "Karolina Lewandowska")]
SEED_ACCOUNTS = {1: {(1, "111111"), (5, "555555")},
                 2: {(2, "222222"), (6, "666666"), (7, "777777")},
                 3: {(3, "333333")},
                 4: {(4, "444444")}}
FIELDS = {"id", "pesel", "name", "type", "accounts"}


def pairs(accounts):
    return {(a["id"], a["number"]) for a in accounts}


def in_list(api, pesel):
    return next(c for c in api.customers.list() if c["pesel"] == pesel)


# ---- list and lookups -----------------------------------------------------

def test_list_contains_seed_customers(api):
    listing = api.customers.list()
    for cid, pesel, name in SEED:
        match = [c for c in listing if c["id"] == cid and c["pesel"] == pesel]
        assert len(match) == 1
        assert match[0]["name"] == name
        assert match[0]["type"] == "INDIVIDUAL"
        assert set(match[0]) == FIELDS


def test_list_accepts_trailing_slash(api):
    assert api.customers.get("/").status_code == 200


@pytest.mark.parametrize("cid,pesel,name", SEED)
def test_get_by_id_includes_accounts(api, cid, pesel, name):
    r = api.customers.get(f"/{cid}")
    assert r.status_code == 200
    body = r.json()
    assert set(body) == FIELDS
    assert (body["id"], body["pesel"], body["name"], body["type"]) == (cid, pesel, name, "INDIVIDUAL")
    assert SEED_ACCOUNTS[cid] <= pairs(body["accounts"])
    # The embedded accounts do not carry customerId.
    assert all(set(a) == {"id", "number"} for a in body["accounts"])


@pytest.mark.parametrize("value", ["0", "-1", "2147483647"])
def test_get_missing_id_is_404(api, value):
    assert api.customers.get(f"/{value}").status_code == 404


@pytest.mark.parametrize("value", ["abc", "2147483648"])
def test_get_non_integer_id_is_400(api, value):
    assert api.customers.get(f"/{value}").status_code == 400


def test_get_by_pesel(api):
    r = api.customers.get("/pesel/12346")
    assert r.status_code == 200
    body = r.json()
    assert (body["id"], body["name"]) == (2, "Anna Malinowska")


def test_get_by_unknown_pesel_is_404(api):
    assert api.customers.get(f"/pesel/{unique('none')}").status_code == 404


@pytest.mark.quirk
def test_pesel_text_after_a_dot_is_ignored(api):
    r = api.customers.get("/pesel/12345.anything")
    assert r.status_code == 200
    assert r.json()["id"] == 1


# ---- create ---------------------------------------------------------------

@pytest.mark.parametrize("ctype", ["INDIVIDUAL", "COMPANY"])
def test_create_then_read(api, ctype):
    pesel = unique("pes")
    created = api.new_customer(pesel=pesel, name="Zoë Ünïcode", type=ctype)
    assert isinstance(created["id"], int)
    assert created == {"id": created["id"], "pesel": pesel, "name": "Zoë Ünïcode",
                       "type": ctype, "accounts": None}
    assert api.customers.get(f"/pesel/{pesel}").json() == created
    assert created in api.customers.list()
    by_id = api.customers.get(f"/{created['id']}").json()
    assert {k: by_id[k] for k in FIELDS - {"accounts"}} == {k: created[k] for k in FIELDS - {"accounts"}}
    assert isinstance(by_id["accounts"], list)


@pytest.mark.parametrize("supplied", [1, 0, 999999])
def test_create_with_id_returns_empty_200_and_stores_nothing(api, supplied):
    pesel = unique("pes")
    r = api.customers.post(json={"id": supplied, "pesel": pesel, "name": "n", "type": "COMPANY"})
    assert r.status_code == 200
    assert r.content == b""
    assert api.customers.get(f"/pesel/{pesel}").status_code == 404


def test_create_without_optional_fields(api):
    pesel = unique("pes")
    created = api.create_raw(api.customers, {"pesel": pesel})
    assert created["name"] is None and created["type"] is None and created["accounts"] is None


def test_create_ignores_unknown_fields(api):
    assert set(api.new_customer(nickname="x")) == FIELDS


@pytest.mark.parametrize("name", ["", "n" * 2000])
def test_create_accepts_any_name_length(api, name):
    assert api.new_customer(name=name)["name"] == name


def test_duplicate_pesel_is_accepted_and_lookup_returns_the_first(api):
    pesel = unique("pes")
    first = api.new_customer(pesel=pesel, name="first")
    second = api.new_customer(pesel=pesel, name="second")
    assert first["id"] != second["id"]
    assert api.customers.get(f"/pesel/{pesel}").json()["name"] == "first"


@pytest.mark.parametrize("body", [
    b"", b"{not json", b"[]", b'{"type":"OTHER"}', b'{"type":"company"}',
    b'{"type":99}', b'{"id":"abc"}', b'{"accounts":"none"}',
])
def test_create_with_bad_body_is_400(api, body):
    r = api.customers.post(content=body, headers={"Content-Type": "application/json"})
    assert r.status_code == 400


def test_create_with_wrong_content_type_is_415(api):
    r = api.customers.post(content=b"hello", headers={"Content-Type": "text/plain"})
    assert r.status_code == 415


@pytest.mark.quirk
def test_numeric_type_is_read_as_enum_position(api):
    assert api.new_customer(type=1)["type"] == "COMPANY"


@pytest.mark.quirk
def test_create_without_pesel_breaks_lookup_of_unknown_pesel(api):
    created = api.create_raw(api.customers, {})
    assert created["pesel"] is None
    assert api.customers.get(f"/pesel/{unique('none')}").status_code == 500
    api.cleanup()
    assert api.customers.get(f"/pesel/{unique('none')}").status_code == 404


# ---- delete ---------------------------------------------------------------

def test_delete_removes_customer(api):
    c = api.new_customer()
    r = api.customers.delete(f"/{c['id']}")
    assert r.status_code == 200
    assert r.json() is True
    assert api.customers.get(f"/pesel/{c['pesel']}").status_code == 404
    assert api.customers.get(f"/{c['id']}").status_code == 404
    again = api.customers.delete(f"/{c['id']}")
    assert again.status_code == 200
    assert again.json() is False


@pytest.mark.parametrize("value", ["0", "-1", "2147483647"])
def test_delete_missing_returns_false(api, value):
    r = api.customers.delete(f"/{value}")
    assert r.status_code == 200
    assert r.json() is False


def test_delete_non_integer_is_400(api):
    assert api.customers.delete("/abc").status_code == 400


@pytest.mark.quirk
def test_id_is_reused_after_deleting_an_older_customer(api):
    older = api.new_customer()
    newer = api.new_customer()
    assert api.customers.delete(f"/{older['id']}").json() is True
    third = api.new_customer()
    assert third["id"] == newer["id"]
    assert api.customers.get(f"/{third['id']}").json()["pesel"] == newer["pesel"]


# ---- unsupported ----------------------------------------------------------

@pytest.mark.parametrize("method,path", [
    ("PUT", "/1"), ("POST", "/1"), ("PUT", ""), ("DELETE", ""),
])
def test_unsupported_method_is_405(api, method, path):
    assert api.customers.request(method, path, json={}).status_code == 405


def test_unknown_path_is_404(api):
    assert api.customers.get("/no/such/path").status_code == 404
