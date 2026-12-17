"""Location: states/provinces and districts."""
import secrets
import string

import pytest

from conftest import unique

COUNTRIES = "/location/backoffice/countries"
PUBLIC_COUNTRIES = "/location/storefront/countries"
STATES = "/location/backoffice/state-or-provinces"
PUBLIC_STATES = "/location/storefront/state-or-provinces"


def _code():
    return "".join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(3))


@pytest.fixture
def cleanup(admin):
    paths = []
    yield paths
    for path in reversed(paths):
        admin.delete(path)


@pytest.fixture
def country(admin, cleanup):
    for _ in range(8):
        r = admin.post(COUNTRIES, json={"id": "new", "code2": _code(), "name": unique("Land"), "code3": "QQQ"})
        if r.status_code == 201:
            cleanup.append(f"{COUNTRIES}/{r.json()['id']}")
            return r.json()
    raise AssertionError(f"create country: {r.status_code}")


def create_state(admin, cleanup, country_id, **fields):
    body = {"name": unique("State"), "code": "SC", "type": "Province", "countryId": country_id}
    body.update(fields)
    r = admin.post(STATES, json=body)
    assert r.status_code == 201, f"create state: {r.status_code}"
    cleanup.append(f"{STATES}/{r.json()['id']}")
    return body, r.json()


def _vn(anonymous):
    return next(c for c in anonymous.ok(PUBLIC_COUNTRIES) if (c["code2"] or "").strip() == "VN")


def _vn_state(anonymous, name):
    vn = _vn(anonymous)
    return next(s for s in anonymous.ok(f"{PUBLIC_STATES}/{vn['id']}") if s["name"] == name)


def test_seeded_vietnam_provinces(anonymous):
    vn = _vn(anonymous)
    states = anonymous.ok(f"{PUBLIC_STATES}/{vn['id']}")
    by_name = {s["name"]: s for s in states}
    assert len(states) == 63
    assert by_name["Hà Nội"]["type"] == "Thành Phố"
    assert by_name["Hồ Chí Minh"]["type"] == "Thành Phố"
    assert by_name["Cà Mau"]["type"] == "Tỉnh"
    assert by_name["Hà Nội"]["code"] is None
    assert all(s["countryId"] == vn["id"] for s in states)


def test_seeded_districts_of_hanoi_and_ca_mau(anonymous):
    hanoi = _vn_state(anonymous, "Hà Nội")
    names = {d["name"] for d in anonymous.ok(f"/location/storefront/district/{hanoi['id']}")}
    assert {"Ba Đình", "Hoàn Kiếm", "Tây Hồ", "Cầu Giấy", "Đống Đa", "Sóc Sơn"} <= names
    ca_mau = _vn_state(anonymous, "Cà Mau")
    names = {d["name"] for d in anonymous.ok(f"/location/storefront/district/{ca_mau['id']}")}
    assert {"Cái Nước", "Năm Căn", "Ngọc Hiển"} <= names
    assert "Ba Đình" not in names


def test_admin_district_endpoint_matches_storefront(admin, anonymous, customer):
    hanoi = _vn_state(anonymous, "Hà Nội")
    public = anonymous.ok(f"/location/storefront/district/{hanoi['id']}")
    assert admin.ok(f"/location/backoffice/district/{hanoi['id']}") == public
    assert anonymous.get(f"/location/backoffice/district/{hanoi['id']}").status_code == 401
    assert customer.get(f"/location/backoffice/district/{hanoi['id']}").status_code == 403


def test_unknown_country_or_state_gives_empty_lists(anonymous):
    assert anonymous.ok(f"{PUBLIC_STATES}/987654321") == []
    assert anonymous.ok("/location/storefront/district/987654321") == []


def test_create_state_and_read_everywhere(admin, anonymous, cleanup, country):
    body, state = create_state(admin, cleanup, country["id"], type="Region", code="R1")
    assert state["name"] == body["name"]
    assert state["code"] == "R1"
    assert state["type"] == "Region"
    assert state["countryId"] == country["id"]
    assert admin.ok(f"{STATES}/{state['id']}") == state
    assert admin.ok(STATES, params={"countryId": country["id"]}) == [state]
    assert anonymous.ok(f"{PUBLIC_STATES}/{country['id']}") == [state]
    assert anonymous.ok(f"/location/storefront/district/{state['id']}") == []


def test_states_of_country_are_sorted_by_name(admin, anonymous, cleanup, country):
    _, b = create_state(admin, cleanup, country["id"], name="Bravo")
    _, a = create_state(admin, cleanup, country["id"], name="Alpha")
    _, c = create_state(admin, cleanup, country["id"], name="Charlie")
    expected = [a["id"], b["id"], c["id"]]
    assert [s["id"] for s in anonymous.ok(f"{PUBLIC_STATES}/{country['id']}")] == expected
    assert [s["id"] for s in admin.ok(STATES, params={"countryId": country["id"]})] == expected


def test_state_paging_by_country_lists_most_recently_changed_first(admin, cleanup, country):
    states = {}
    for name in ("Alpha", "Bravo", "Charlie"):
        body, states[name] = create_state(admin, cleanup, country["id"], name=name)
    first = admin.ok(f"{STATES}/paging", params={"pageNo": 0, "pageSize": 2, "countryId": country["id"]})
    assert [s["name"] for s in first["stateOrProvinceContent"]] == ["Charlie", "Bravo"]
    assert (first["pageNo"], first["pageSize"], first["totalElements"], first["totalPages"], first["isLast"]) == \
        (0, 2, 3, 2, False)
    second = admin.ok(f"{STATES}/paging", params={"pageNo": 1, "pageSize": 2, "countryId": country["id"]})
    assert [s["name"] for s in second["stateOrProvinceContent"]] == ["Alpha"]
    assert second["isLast"] is True
    alpha = states["Alpha"]
    update = {"name": "Alpha", "code": "A2", "type": "Province", "countryId": country["id"]}
    assert admin.put(f"{STATES}/{alpha['id']}", json=update).status_code == 204
    again = admin.ok(f"{STATES}/paging", params={"pageNo": 0, "pageSize": 10, "countryId": country["id"]})
    assert [s["name"] for s in again["stateOrProvinceContent"]] == ["Alpha", "Charlie", "Bravo"]


@pytest.mark.quirk
def test_state_lists_without_country_are_empty(admin):
    assert admin.ok(STATES) == []
    page = admin.ok(f"{STATES}/paging")
    assert page["stateOrProvinceContent"] == []
    assert page["totalElements"] == 0


def test_same_state_name_allowed_in_different_countries(admin, cleanup, country):
    body, _ = create_state(admin, cleanup, country["id"])
    other = None
    for _ in range(8):
        r = admin.post(COUNTRIES, json={"id": "new", "code2": _code(), "name": unique("Land"), "code3": "QQQ"})
        if r.status_code == 201:
            other = r.json()
            cleanup.append(f"{COUNTRIES}/{other['id']}")
            break
    assert other is not None
    _, twin = create_state(admin, cleanup, other["id"], name=body["name"])
    assert twin["name"] == body["name"]
    assert twin["countryId"] == other["id"]


def test_duplicate_state_name_in_country_is_rejected(admin, cleanup, country):
    body, _ = create_state(admin, cleanup, country["id"])
    assert admin.post(STATES, json={**body, "name": body["name"].lower()}).status_code == 400
    assert len(admin.ok(STATES, params={"countryId": country["id"]})) == 1


def test_create_state_validation(admin, cleanup, country):
    assert admin.post(STATES, json={"name": "", "countryId": country["id"]}).status_code == 400
    assert admin.post(STATES, json={"name": "x" * 451, "countryId": country["id"]}).status_code == 400
    assert admin.post(STATES, json={"name": unique("S"), "code": "c" * 256, "countryId": country["id"]}).status_code == 400
    assert admin.post(STATES, json={"name": unique("S"), "countryId": 987654321}).status_code == 404
    assert admin.ok(STATES, params={"countryId": country["id"]}) == []


def test_update_state(admin, cleanup, country):
    _, state = create_state(admin, cleanup, country["id"])
    new = {"name": unique("Renamed"), "code": "N2", "type": "Territory", "countryId": country["id"]}
    assert admin.put(f"{STATES}/{state['id']}", json=new).status_code == 204
    got = admin.ok(f"{STATES}/{state['id']}")
    assert got == {"id": state["id"], "name": new["name"], "code": "N2", "type": "Territory",
                   "countryId": country["id"]}


def test_update_state_to_sibling_name_is_rejected(admin, cleanup, country):
    first, _ = create_state(admin, cleanup, country["id"])
    _, second = create_state(admin, cleanup, country["id"])
    r = admin.put(f"{STATES}/{second['id']}", json={**first, "name": first["name"].upper()})
    assert r.status_code == 400
    assert admin.ok(f"{STATES}/{second['id']}") == second
    assert admin.put(f"{STATES}/987654321", json=first).status_code == 404


def test_delete_state(admin, anonymous, cleanup, country):
    _, state = create_state(admin, cleanup, country["id"])
    assert admin.delete(f"{STATES}/{state['id']}").status_code == 204
    assert admin.get(f"{STATES}/{state['id']}").status_code == 404
    assert anonymous.ok(f"{PUBLIC_STATES}/{country['id']}") == []
    assert admin.delete(f"{STATES}/{state['id']}").status_code == 404


def test_state_and_country_names_lookup(admin, anonymous, cleanup, country):
    _, state = create_state(admin, cleanup, country["id"])
    hanoi = _vn_state(anonymous, "Hà Nội")
    rows = admin.ok(f"{STATES}/state-country-names",
                    params={"stateOrProvinceIds": [state["id"], hanoi["id"], 987654321]})
    by_id = {r["stateOrProvinceId"]: r for r in rows}
    assert len(rows) == 2
    assert by_id[state["id"]] == {"stateOrProvinceId": state["id"], "stateOrProvinceName": state["name"],
                                  "countryName": country["name"]}
    assert by_id[hanoi["id"]]["stateOrProvinceName"] == "Hà Nội"
    assert by_id[hanoi["id"]]["countryName"] == "Viet Nam"
    assert admin.get(f"{STATES}/state-country-names").status_code == 400


def test_state_admin_endpoints_require_admin(anonymous, customer):
    body = {"name": unique("S"), "countryId": 1}
    assert anonymous.get(f"{STATES}/1").status_code == 401
    assert customer.get(f"{STATES}/1").status_code == 403
    assert customer.post(STATES, json=body).status_code == 403
    assert customer.put(f"{STATES}/1", json=body).status_code == 403
    assert customer.delete(f"{STATES}/1").status_code == 403
    assert customer.get(f"{STATES}/paging").status_code == 403
