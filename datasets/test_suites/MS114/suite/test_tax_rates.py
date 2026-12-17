"""Tax: tax rates, paging with location names, and tax percent lookups."""
import secrets
import string

import pytest

from conftest import unique

CLASSES = "/tax/backoffice/tax-classes"
RATES = "/tax/backoffice/tax-rates"
PERCENT = f"{RATES}/tax-percent"
BATCH = f"{RATES}/location-based-batch"


@pytest.fixture
def cleanup(admin):
    paths = []
    yield paths
    for path in reversed(paths):
        admin.delete(path)


@pytest.fixture
def tax_class(admin, cleanup):
    r = admin.post(CLASSES, json={"id": "new", "name": unique("Tax")})
    assert r.status_code == 201
    created = r.json()
    cleanup.append(f"{CLASSES}/{created['id']}")
    return created


@pytest.fixture
def vn(anonymous):
    """Seeded Viet Nam id and state ids by name."""
    country = next(c for c in anonymous.ok("/location/storefront/countries") if (c["code2"] or "").strip() == "VN")
    states = {s["name"]: s["id"] for s in anonymous.ok(f"/location/storefront/state-or-provinces/{country['id']}")}
    return country["id"], states


def create_rate(admin, cleanup, **body):
    r = admin.post(RATES, json=body)
    assert r.status_code == 201, f"create tax rate: {r.status_code}"
    cleanup.insert(0, f"{RATES}/{r.json()['id']}")  # delete rates before their class
    return r.json()


def percent(admin, **params):
    r = admin.get(PERCENT, params=params)
    assert r.status_code == 200
    return r.json()


def find_in_paging(admin, rate_id):
    page_no = 0
    while True:
        page = admin.ok(f"{RATES}/paging", params={"pageNo": page_no, "pageSize": 50})
        for row in page["taxRateGetDetailContent"]:
            if row["id"] == rate_id:
                return row
        if page["isLast"]:
            return None
        page_no += 1


def test_seeded_vat_rate_for_ho_chi_minh(admin, vn):
    country, states = vn
    vat = next(c for c in admin.ok(CLASSES) if c["name"] == "Value Added Tax (VAT)")
    assert percent(admin, taxClassId=vat["id"], countryId=country, stateOrProvinceId=states["Hồ Chí Minh"],
                   zipCode="70000") == 8.0
    page = admin.ok(f"{RATES}/paging", params={"pageNo": 0, "pageSize": 1000})
    rows = [(r["rate"], r["zipCode"], r["taxClassName"], r["stateOrProvinceName"], r["countryName"])
            for r in page["taxRateGetDetailContent"]]
    assert (8.0, "70000", "Value Added Tax (VAT)", "Hồ Chí Minh", "Viet Nam") in rows


def test_create_rate_and_read_back(admin, cleanup, tax_class, vn):
    country, states = vn
    body = {"rate": 10.5, "zipCode": "10000", "taxClassId": tax_class["id"],
            "stateOrProvinceId": states["Hà Nội"], "countryId": country}
    created = create_rate(admin, cleanup, **body)
    assert {k: created[k] for k in body} == body
    assert admin.ok(f"{RATES}/{created['id']}") == created
    row = find_in_paging(admin, created["id"])
    assert row == {"id": created["id"], "rate": 10.5, "zipCode": "10000", "taxClassName": tax_class["name"],
                   "stateOrProvinceName": "Hà Nội", "countryName": "Viet Nam"}


def test_tax_percent_matches_class_location_and_zip(admin, cleanup, tax_class, vn):
    country, states = vn
    hanoi = states["Hà Nội"]
    create_rate(admin, cleanup, rate=10.5, zipCode="10000", taxClassId=tax_class["id"],
                stateOrProvinceId=hanoi, countryId=country)
    assert percent(admin, taxClassId=tax_class["id"], countryId=country, stateOrProvinceId=hanoi,
                   zipCode="10000") == 10.5
    # Any mismatch gives 0.
    assert percent(admin, taxClassId=tax_class["id"], countryId=country, stateOrProvinceId=hanoi,
                   zipCode="99999") == 0.0
    assert percent(admin, taxClassId=tax_class["id"], countryId=country, stateOrProvinceId=states["Cà Mau"],
                   zipCode="10000") == 0.0
    assert percent(admin, taxClassId=tax_class["id"], countryId=country, stateOrProvinceId=hanoi) == 0.0
    assert percent(admin, taxClassId=tax_class["id"], countryId=country) == 0.0


def test_rate_without_zip_applies_to_every_zip(admin, cleanup, tax_class, vn):
    country, states = vn
    create_rate(admin, cleanup, rate=7.0, taxClassId=tax_class["id"], stateOrProvinceId=states["Cà Mau"],
                countryId=country)
    for zip_code in ("97000", "12345"):
        assert percent(admin, taxClassId=tax_class["id"], countryId=country,
                       stateOrProvinceId=states["Cà Mau"], zipCode=zip_code) == 7.0
    assert percent(admin, taxClassId=tax_class["id"], countryId=country, stateOrProvinceId=states["Cà Mau"]) == 7.0
    rows = admin.ok(BATCH, params={"taxClassIds": [tax_class["id"]], "countryId": country,
                                   "stateOrProvinceId": states["Cà Mau"], "zipCode": "12345"})
    assert [(r["rate"], r["zipCode"]) for r in rows] == [(7.0, None)]


def test_tax_percent_requires_class_and_country(admin):
    assert admin.get(PERCENT, params={"countryId": 1}).status_code == 400
    assert admin.get(PERCENT, params={"taxClassId": 1}).status_code == 400


def test_location_based_batch(admin, cleanup, vn):
    country, states = vn
    hanoi = states["Hà Nội"]
    classes = []
    for _ in range(3):
        r = admin.post(CLASSES, json={"id": "new", "name": unique("Tax")})
        classes.append(r.json())
        cleanup.append(f"{CLASSES}/{r.json()['id']}")
    a = create_rate(admin, cleanup, rate=5.0, zipCode="10000", taxClassId=classes[0]["id"],
                    stateOrProvinceId=hanoi, countryId=country)
    b = create_rate(admin, cleanup, rate=9.0, zipCode="10000", taxClassId=classes[1]["id"],
                    stateOrProvinceId=hanoi, countryId=country)
    create_rate(admin, cleanup, rate=3.0, zipCode="10000", taxClassId=classes[2]["id"],
                stateOrProvinceId=hanoi, countryId=country)
    rows = admin.ok(BATCH, params={"taxClassIds": [classes[0]["id"], classes[1]["id"]], "countryId": country,
                                   "stateOrProvinceId": hanoi, "zipCode": "10000"})
    assert sorted(rows, key=lambda r: r["rate"]) == [a, b]
    assert admin.ok(BATCH, params={"taxClassIds": [classes[0]["id"]], "countryId": country,
                                   "stateOrProvinceId": hanoi, "zipCode": "55555"}) == []
    assert admin.get(BATCH, params={"countryId": country}).status_code == 400


def test_full_flow_new_country_state_and_rate(admin, cleanup, tax_class):
    code = "".join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(3))
    r = admin.post("/location/backoffice/countries",
                   json={"id": "new", "code2": code, "name": unique("Land"), "code3": "QQQ"})
    assert r.status_code == 201
    country = r.json()
    cleanup.append(f"/location/backoffice/countries/{country['id']}")
    r = admin.post("/location/backoffice/state-or-provinces",
                   json={"name": unique("State"), "countryId": country["id"]})
    assert r.status_code == 201
    state = r.json()
    cleanup.insert(0, f"/location/backoffice/state-or-provinces/{state['id']}")
    rate = create_rate(admin, cleanup, rate=12.25, zipCode="", taxClassId=tax_class["id"],
                       stateOrProvinceId=state["id"], countryId=country["id"])
    assert percent(admin, taxClassId=tax_class["id"], countryId=country["id"], stateOrProvinceId=state["id"],
                   zipCode="ANY-1") == 12.25
    row = find_in_paging(admin, rate["id"])
    assert (row["stateOrProvinceName"], row["countryName"], row["taxClassName"]) == \
        (state["name"], country["name"], tax_class["name"])


def test_update_tax_rate(admin, cleanup, tax_class, vn):
    country, states = vn
    created = create_rate(admin, cleanup, rate=10.0, zipCode="10000", taxClassId=tax_class["id"],
                          stateOrProvinceId=states["Hà Nội"], countryId=country)
    new = {"rate": 12.0, "zipCode": "20000", "taxClassId": tax_class["id"],
           "stateOrProvinceId": states["Cà Mau"], "countryId": country}
    assert admin.put(f"{RATES}/{created['id']}", json=new).status_code == 204
    assert admin.ok(f"{RATES}/{created['id']}") == {"id": created["id"], **new}
    assert percent(admin, taxClassId=tax_class["id"], countryId=country, stateOrProvinceId=states["Cà Mau"],
                   zipCode="20000") == 12.0
    assert percent(admin, taxClassId=tax_class["id"], countryId=country, stateOrProvinceId=states["Hà Nội"],
                   zipCode="10000") == 0.0
    assert admin.put(f"{RATES}/{created['id']}", json={**new, "taxClassId": 987654321}).status_code == 404
    assert admin.put(f"{RATES}/987654321", json=new).status_code == 404


def test_delete_tax_rate(admin, cleanup, tax_class, vn):
    country, states = vn
    created = create_rate(admin, cleanup, rate=4.0, zipCode="10000", taxClassId=tax_class["id"],
                          stateOrProvinceId=states["Hà Nội"], countryId=country)
    assert admin.delete(f"{RATES}/{created['id']}").status_code == 204
    assert admin.get(f"{RATES}/{created['id']}").status_code == 404
    assert percent(admin, taxClassId=tax_class["id"], countryId=country, stateOrProvinceId=states["Hà Nội"],
                   zipCode="10000") == 0.0
    assert admin.delete(f"{RATES}/{created['id']}").status_code == 404


def test_tax_class_in_use_cannot_be_deleted(admin, cleanup, tax_class, vn):
    country, states = vn
    create_rate(admin, cleanup, rate=4.0, taxClassId=tax_class["id"], stateOrProvinceId=states["Hà Nội"],
                countryId=country)
    assert admin.delete(f"{CLASSES}/{tax_class['id']}").status_code == 400
    assert admin.ok(f"{CLASSES}/{tax_class['id']}") == tax_class


def test_create_tax_rate_validation(admin, tax_class, vn):
    country, states = vn
    base = {"rate": 1.0, "zipCode": "10000", "taxClassId": tax_class["id"],
            "stateOrProvinceId": states["Hà Nội"], "countryId": country}
    assert admin.post(RATES, json={**base, "rate": None}).status_code == 400
    assert admin.post(RATES, json={**base, "countryId": None}).status_code == 400
    assert admin.post(RATES, json={**base, "taxClassId": None}).status_code == 400
    assert admin.post(RATES, json={**base, "zipCode": "1" * 26}).status_code == 400
    assert admin.post(RATES, json={**base, "taxClassId": 987654321}).status_code == 404
    assert admin.get(f"{RATES}/987654321").status_code == 404
    assert percent(admin, taxClassId=tax_class["id"], countryId=country, stateOrProvinceId=states["Hà Nội"],
                   zipCode="10000") == 0.0


@pytest.mark.quirk
def test_tax_rate_without_state_is_rejected(admin, tax_class, vn):
    country, _ = vn
    assert admin.post(RATES, json={"rate": 5.0, "taxClassId": tax_class["id"], "countryId": country}).status_code == 400


def test_tax_rate_endpoints_require_admin(anonymous, customer):
    body = {"rate": 1.0, "taxClassId": 1, "stateOrProvinceId": 1, "countryId": 1}
    assert anonymous.get(f"{RATES}/paging").status_code == 401
    assert anonymous.get(PERCENT, params={"taxClassId": 1, "countryId": 1}).status_code == 401
    assert customer.get(f"{RATES}/paging").status_code == 403
    assert customer.get(PERCENT, params={"taxClassId": 1, "countryId": 1}).status_code == 403
    assert customer.get(BATCH, params={"taxClassIds": [1], "countryId": 1}).status_code == 403
    assert customer.post(RATES, json=body).status_code == 403
    assert customer.put(f"{RATES}/1", json=body).status_code == 403
    assert customer.delete(f"{RATES}/1").status_code == 403
