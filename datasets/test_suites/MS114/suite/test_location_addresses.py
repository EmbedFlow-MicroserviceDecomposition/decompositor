"""Location: storefront address records."""
import pytest

ADDRESSES = "/location/storefront/addresses"


def hanoi(anonymous):
    """Seeded Viet Nam / Hà Nội ids and Hà Nội district ids by name."""
    vn = next(c for c in anonymous.ok("/location/storefront/countries") if (c["code2"] or "").strip() == "VN")
    state = next(s for s in anonymous.ok(f"/location/storefront/state-or-provinces/{vn['id']}")
                 if s["name"] == "Hà Nội")
    districts = {d["name"]: d["id"] for d in anonymous.ok(f"/location/storefront/district/{state['id']}")}
    return vn["id"], state["id"], districts


@pytest.fixture
def place(anonymous):
    return hanoi(anonymous)


def body(place, **fields):
    country, state, districts = place
    b = {"contactName": "Alice Nguyen", "phone": "0901234567", "addressLine1": "12 Trang Tien",
         "addressLine2": "Floor 3", "city": "Hanoi", "zipCode": "10000",
         "districtId": districts["Ba Đình"], "stateOrProvinceId": state, "countryId": country}
    b.update(fields)
    return b


def test_create_and_get_address_with_names(customer, anonymous, place):
    b = body(place)
    r = customer.post(ADDRESSES, json=b)
    assert r.status_code == 200
    created = r.json()
    assert {k: created[k] for k in b} == b
    got = anonymous.ok(f"{ADDRESSES}/{created['id']}")
    assert {k: got[k] for k in b} == b
    assert got["districtName"] == "Ba Đình"
    assert got["stateOrProvinceName"] == "Hà Nội"
    assert got["countryName"] == "Viet Nam"
    customer.delete(f"{ADDRESSES}/{created['id']}")


def test_update_address_replaces_fields(customer, anonymous, place):
    created = customer.post(ADDRESSES, json=body(place)).json()
    new = body(place, contactName="Carol Tran", addressLine1="5 Hang Bai", districtId=place[2]["Hoàn Kiếm"],
               zipCode="11000")
    del new["addressLine2"]
    assert customer.put(f"{ADDRESSES}/{created['id']}", json=new).status_code == 204
    got = anonymous.ok(f"{ADDRESSES}/{created['id']}")
    assert got["contactName"] == "Carol Tran"
    assert got["addressLine1"] == "5 Hang Bai"
    assert got["addressLine2"] is None
    assert got["zipCode"] == "11000"
    assert got["districtName"] == "Hoàn Kiếm"
    customer.delete(f"{ADDRESSES}/{created['id']}")


def test_get_addresses_by_ids(customer, anonymous, place):
    a = customer.post(ADDRESSES, json=body(place, contactName="A")).json()
    b = customer.post(ADDRESSES, json=body(place, contactName="B")).json()
    rows = anonymous.ok(ADDRESSES, params={"ids": [a["id"], b["id"], 987654321]})
    assert sorted((r["id"], r["contactName"]) for r in rows) == sorted([(a["id"], "A"), (b["id"], "B")])
    assert anonymous.ok(ADDRESSES, params={"ids": [987654321]}) == []
    assert anonymous.get(ADDRESSES).status_code == 400
    for x in (a, b):
        customer.delete(f"{ADDRESSES}/{x['id']}")


def test_delete_address(customer, anonymous, place):
    created = customer.post(ADDRESSES, json=body(place)).json()
    assert customer.delete(f"{ADDRESSES}/{created['id']}").status_code == 200
    assert anonymous.get(f"{ADDRESSES}/{created['id']}").status_code == 404
    assert customer.delete(f"{ADDRESSES}/{created['id']}").status_code == 404
    assert customer.put(f"{ADDRESSES}/{created['id']}", json=body(place)).status_code == 404
    assert anonymous.get(f"{ADDRESSES}/987654321").status_code == 404


def test_create_address_validation(customer, place):
    assert customer.post(ADDRESSES, json=body(place, countryId=None)).status_code == 400
    assert customer.post(ADDRESSES, json=body(place, zipCode="1" * 26)).status_code == 400
    assert customer.post(ADDRESSES, json=body(place, phone="1" * 26)).status_code == 400
    assert customer.post(ADDRESSES, json=body(place, countryId=987654321)).status_code == 404


@pytest.mark.quirk
def test_create_address_with_unknown_state_or_district_is_bad_request(customer, place):
    assert customer.post(ADDRESSES, json=body(place, stateOrProvinceId=987654321)).status_code == 400
    assert customer.post(ADDRESSES, json=body(place, districtId=987654321)).status_code == 400
