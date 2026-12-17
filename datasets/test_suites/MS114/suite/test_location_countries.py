"""Location: countries (public reads and ADMIN CRUD)."""
import secrets
import string

import pytest

from conftest import unique

COUNTRIES = "/location/backoffice/countries"
PUBLIC_COUNTRIES = "/location/storefront/countries"
STATES = "/location/backoffice/state-or-provinces"


def _code(length=3):
    alphabet = string.ascii_uppercase + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(length))


def _country_body(**fields):
    body = {"id": "new", "code2": _code(), "name": unique("Land"), "code3": "QQQ",
            "isBillingEnabled": True, "isShippingEnabled": False, "isCityEnabled": True,
            "isZipCodeEnabled": False, "isDistrictEnabled": True}
    body.update(fields)
    return body


def create_country(admin, **fields):
    """Create a uniquely coded country; retry on the rare random code clash."""
    for _ in range(8):
        body = _country_body(**fields)
        r = admin.post(COUNTRIES, json=body)
        if r.status_code == 201:
            return body, r.json()
        if "code2" in fields:
            break
    raise AssertionError(f"create country: {r.status_code}")


@pytest.fixture
def cleanup(admin):
    paths = []
    yield paths
    for path in reversed(paths):
        admin.delete(path)


def _seeded(anonymous, code2):
    countries = anonymous.ok(PUBLIC_COUNTRIES)
    return next(c for c in countries if (c["code2"] or "").strip() == code2)


def test_public_country_list_contains_seeded_countries(anonymous):
    countries = anonymous.ok(PUBLIC_COUNTRIES)
    by_code = {(c["code2"] or "").strip(): c for c in countries}
    assert by_code["VN"]["name"] == "Viet Nam"
    assert by_code["VN"]["code3"] == "VNM"
    assert by_code["US"]["name"] == "United States"
    assert by_code["CA"]["name"] == "Canada"
    assert by_code["CA"]["code3"] == "CAN"
    vn = by_code["VN"]
    assert (vn["isBillingEnabled"], vn["isShippingEnabled"], vn["isCityEnabled"], vn["isZipCodeEnabled"],
            vn["isDistrictEnabled"]) == (False, False, True, True, True)
    assert len(countries) >= 245


def test_admin_gets_country_by_id(admin, anonymous):
    vn = _seeded(anonymous, "VN")
    got = admin.ok(f"{COUNTRIES}/{vn['id']}")
    assert got == vn


def test_country_lists_are_sorted_by_name(admin, cleanup):
    prefix = unique("Zq")
    _, beta = create_country(admin, name=f"{prefix} Beta")
    cleanup.append(f"{COUNTRIES}/{beta['id']}")
    _, alpha = create_country(admin, name=f"{prefix} Alpha")
    cleanup.append(f"{COUNTRIES}/{alpha['id']}")
    for listing in (admin.ok(COUNTRIES), admin.ok(PUBLIC_COUNTRIES)):
        ids = [c["id"] for c in listing]
        assert ids.index(alpha["id"]) < ids.index(beta["id"])


def test_create_country_echoes_fields_and_is_visible(admin, anonymous, cleanup):
    body, created = create_country(admin)
    cleanup.append(f"{COUNTRIES}/{created['id']}")
    expected = {k: v for k, v in body.items() if k != "id"}
    assert {k: created[k] for k in expected} == expected
    assert admin.ok(f"{COUNTRIES}/{created['id']}") == created
    public = {c["id"]: c for c in anonymous.ok(PUBLIC_COUNTRIES)}
    assert public[created["id"]] == created


@pytest.mark.quirk
def test_two_letter_country_code_is_space_padded(admin, cleanup):
    created = None
    for _ in range(20):
        r = admin.post(COUNTRIES, json=_country_body(code2=_code(2)))
        if r.status_code == 201:
            created = r.json()
            break
    assert created is not None
    cleanup.append(f"{COUNTRIES}/{created['id']}")
    assert len(created["code2"]) == 2
    stored = admin.ok(f"{COUNTRIES}/{created['id']}")
    assert stored["code2"] == created["code2"] + " "


def test_create_country_duplicate_code_is_rejected(admin, cleanup):
    body, created = create_country(admin)
    cleanup.append(f"{COUNTRIES}/{created['id']}")
    r = admin.post(COUNTRIES, json={**body, "name": unique("Land")})
    assert r.status_code == 400
    r = admin.post(COUNTRIES, json={**body, "code2": body["code2"].lower(), "name": unique("Land")})
    assert r.status_code == 400


def test_create_country_duplicate_name_is_rejected_case_insensitively(admin, cleanup):
    body, created = create_country(admin)
    cleanup.append(f"{COUNTRIES}/{created['id']}")
    r = admin.post(COUNTRIES, json=_country_body(name=body["name"].upper()))
    assert r.status_code == 400
    assert admin.post(COUNTRIES, json=_country_body(name="Viet Nam")).status_code == 400


def test_create_country_validation(admin):
    for override in ({"code2": "ABCD"}, {"code2": ""}, {"name": ""}, {"name": "x" * 451},
                     {"code3": "ABCD"}, {"id": ""}):
        body = _country_body(**override)
        assert admin.post(COUNTRIES, json=body).status_code == 400, override
        if body["name"]:
            assert body["name"] not in [c["name"] for c in admin.ok(COUNTRIES)]


def test_update_country_changes_fields(admin, cleanup):
    body, created = create_country(admin)
    cleanup.append(f"{COUNTRIES}/{created['id']}")
    new = {**body, "name": body["name"] + "-u", "code3": "RRR", "isShippingEnabled": True,
           "isBillingEnabled": False}
    assert admin.put(f"{COUNTRIES}/{created['id']}", json=new).status_code == 204
    got = admin.ok(f"{COUNTRIES}/{created['id']}")
    assert got["name"] == new["name"]
    assert got["code3"] == "RRR"
    assert got["isShippingEnabled"] is True
    assert got["isBillingEnabled"] is False
    assert got["code2"] == body["code2"]
    # Saving with its own name and code again is not a duplicate.
    assert admin.put(f"{COUNTRIES}/{created['id']}", json=new).status_code == 204


def test_update_country_rejects_name_or_code_of_another_country(admin, cleanup):
    body, created = create_country(admin)
    cleanup.append(f"{COUNTRIES}/{created['id']}")
    path = f"{COUNTRIES}/{created['id']}"
    assert admin.put(path, json={**body, "name": "viet nam"}).status_code == 400
    assert admin.put(path, json={**body, "code2": "vn"}).status_code == 400
    assert admin.ok(path) == created


def test_update_missing_country_is_not_found(admin):
    assert admin.put(f"{COUNTRIES}/987654321", json=_country_body()).status_code == 404
    assert admin.get(f"{COUNTRIES}/987654321").status_code == 404


def test_delete_country_then_gone(admin, anonymous):
    _, created = create_country(admin)
    path = f"{COUNTRIES}/{created['id']}"
    assert admin.delete(path).status_code == 204
    assert admin.get(path).status_code == 404
    assert created["id"] not in [c["id"] for c in anonymous.ok(PUBLIC_COUNTRIES)]
    assert admin.delete(path).status_code == 404


def test_country_with_states_cannot_be_deleted(admin, cleanup):
    _, country = create_country(admin)
    cleanup.append(f"{COUNTRIES}/{country['id']}")
    r = admin.post(STATES, json={"name": unique("St"), "code": "S", "type": "Province", "countryId": country["id"]})
    assert r.status_code == 201
    cleanup.append(f"{STATES}/{r.json()['id']}")
    assert admin.delete(f"{COUNTRIES}/{country['id']}").status_code == 400
    assert admin.get(f"{COUNTRIES}/{country['id']}").status_code == 200


def test_country_paging(admin):
    page = admin.ok(f"{COUNTRIES}/paging", params={"pageNo": 1, "pageSize": 7})
    assert page["pageNo"] == 1
    assert page["pageSize"] == 7
    assert len(page["countryContent"]) == 7
    assert page["totalElements"] >= 245
    assert page["totalPages"] == -(-page["totalElements"] // 7)
    assert page["isLast"] is False
    default = admin.ok(f"{COUNTRIES}/paging")
    assert default["pageNo"] == 0 and default["pageSize"] == 10
    assert len(default["countryContent"]) == 10


def test_country_paging_beyond_last_page_is_empty(admin):
    page = admin.ok(f"{COUNTRIES}/paging", params={"pageNo": 100000, "pageSize": 10})
    assert page["countryContent"] == []
    assert page["isLast"] is True
    assert page["pageNo"] == 100000


def test_country_admin_endpoints_require_admin(anonymous, customer):
    body = _country_body()
    assert anonymous.get(COUNTRIES).status_code == 401
    assert anonymous.get(f"{COUNTRIES}/paging").status_code == 401
    assert customer.get(COUNTRIES).status_code == 403
    assert customer.post(COUNTRIES, json=body).status_code == 403
    assert customer.put(f"{COUNTRIES}/1", json=body).status_code == 403
    assert customer.delete(f"{COUNTRIES}/1").status_code == 403
    assert customer.get(PUBLIC_COUNTRIES).status_code == 200
