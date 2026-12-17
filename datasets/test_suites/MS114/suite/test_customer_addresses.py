"""Customer: a logged-in customer's own address book and default address."""
import pytest

USER_ADDRESS = "/customer/storefront/user-address"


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
         "city": "Hanoi", "zipCode": "10000", "districtId": districts["Ba Đình"],
         "stateOrProvinceId": state, "countryId": country}
    b.update(fields)
    return b


def add(customer, place, **fields):
    r = customer.post(USER_ADDRESS, json=body(place, **fields))
    assert r.status_code == 200, f"add address: {r.status_code}"
    return r.json()


def test_new_customer_has_no_addresses(customer):
    assert customer.ok(USER_ADDRESS) == []
    assert customer.get(f"{USER_ADDRESS}/default-address").status_code == 404


def test_first_address_becomes_default(customer, place):
    b = body(place)
    created = add(customer, place)
    assert created["isActive"] is True
    assert created["userId"] == customer.ok("/customer/storefront/customer/profile")["id"]
    assert {k: created["addressGetVm"][k] for k in b} == b
    rows = customer.ok(USER_ADDRESS)
    assert len(rows) == 1
    row = rows[0]
    assert row["id"] == created["addressGetVm"]["id"]
    assert row["isActive"] is True
    assert {k: row[k] for k in b} == b
    assert (row["districtName"], row["stateOrProvinceName"], row["countryName"]) == ("Ba Đình", "Hà Nội", "Viet Nam")
    default = customer.ok(f"{USER_ADDRESS}/default-address")
    assert default["id"] == row["id"]
    assert default["contactName"] == "Alice Nguyen"
    assert default["districtName"] == "Ba Đình"


def test_choose_default_address(customer, place):
    first = add(customer, place, contactName="First")
    second = add(customer, place, contactName="Second", districtId=place[2]["Hoàn Kiếm"])
    assert second["isActive"] is False
    rows = customer.ok(USER_ADDRESS)
    assert [(r["contactName"], r["isActive"]) for r in rows] == [("First", True), ("Second", False)]

    assert customer.put(f"{USER_ADDRESS}/{second['addressGetVm']['id']}").status_code == 200
    rows = customer.ok(USER_ADDRESS)
    assert [(r["contactName"], r["isActive"]) for r in rows] == [("Second", True), ("First", False)]
    default = customer.ok(f"{USER_ADDRESS}/default-address")
    assert default["id"] == second["addressGetVm"]["id"]
    assert default["districtName"] == "Hoàn Kiếm"
    assert first["addressGetVm"]["id"] != second["addressGetVm"]["id"]


def test_delete_address(customer, place):
    a = add(customer, place, contactName="Keep")
    b = add(customer, place, contactName="Drop")
    assert customer.delete(f"{USER_ADDRESS}/{b['addressGetVm']['id']}").status_code == 200
    assert [r["contactName"] for r in customer.ok(USER_ADDRESS)] == ["Keep"]
    assert customer.delete(f"{USER_ADDRESS}/{b['addressGetVm']['id']}").status_code == 404
    assert customer.ok(f"{USER_ADDRESS}/default-address")["id"] == a["addressGetVm"]["id"]


def test_deleting_default_address_leaves_no_default(customer, place):
    a = add(customer, place, contactName="Only default")
    add(customer, place, contactName="Other")
    assert customer.delete(f"{USER_ADDRESS}/{a['addressGetVm']['id']}").status_code == 200
    assert [(r["contactName"], r["isActive"]) for r in customer.ok(USER_ADDRESS)] == [("Other", False)]
    assert customer.get(f"{USER_ADDRESS}/default-address").status_code == 404


def test_customers_only_see_and_change_their_own_addresses(shop, place):
    owner, other = shop.new_customer(), shop.new_customer()
    a = add(owner, place, contactName="Owner home")
    address_id = a["addressGetVm"]["id"]
    assert other.ok(USER_ADDRESS) == []
    assert other.delete(f"{USER_ADDRESS}/{address_id}").status_code == 404
    other.put(f"{USER_ADDRESS}/{address_id}")
    assert other.ok(USER_ADDRESS) == []
    assert other.get(f"{USER_ADDRESS}/default-address").status_code == 404
    rows = owner.ok(USER_ADDRESS)
    assert [(r["id"], r["isActive"]) for r in rows] == [(address_id, True)]


@pytest.mark.quirk
def test_choosing_unknown_address_clears_default(customer, place):
    add(customer, place)
    assert customer.put(f"{USER_ADDRESS}/987654321").status_code == 200
    assert [r["isActive"] for r in customer.ok(USER_ADDRESS)] == [False]
    assert customer.get(f"{USER_ADDRESS}/default-address").status_code == 404


@pytest.mark.quirk
def test_address_book_rejects_anonymous_with_forbidden(anonymous, place):
    assert anonymous.get(USER_ADDRESS).status_code == 403
    assert anonymous.get(f"{USER_ADDRESS}/default-address").status_code == 403
    assert anonymous.post(USER_ADDRESS, json=body(place)).status_code == 403
    assert anonymous.delete(f"{USER_ADDRESS}/1").status_code == 403


@pytest.mark.quirk
def test_invalid_address_gives_server_error(customer, place):
    assert customer.post(USER_ADDRESS, json=body(place, countryId=987654321)).status_code == 500
    assert customer.post(USER_ADDRESS, json=body(place, phone="1" * 26)).status_code == 500
    assert customer.ok(USER_ADDRESS) == []
