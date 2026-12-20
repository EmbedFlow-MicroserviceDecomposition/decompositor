import pytest

from conftest import unique, unused_ref

FIELDS = {"id", "organizationId", "departmentId", "name", "age", "position"}

SEED = [
    ("John Smith", 34, "Analyst"), ("Darren Hamilton", 37, "Manager"), ("Tom Scott", 26, "Developer"),
    ("Anna London", 39, "Analyst"), ("Patrick Dempsey", 27, "Developer"), ("Kevin Price", 38, "Developer"),
    ("Ian Scott", 34, "Developer"), ("Andrew Campton", 30, "Manager"), ("Steve Franklin", 25, "Developer"),
    ("Elisabeth Smith", 30, "Developer"),
]


def test_seed_employees_are_listed(api):
    listed = {(e["name"], e["age"], e["position"]) for e in api.employees.ok()}
    assert set(SEED) <= listed


def test_create_returns_record_and_it_can_be_read(api):
    body = {"organizationId": unused_ref(), "departmentId": unused_ref(),
            "name": unique(), "age": 41, "position": "Tester"}
    created = api.employees.create(body)
    assert set(created) == FIELDS
    assert isinstance(created["id"], int)
    assert created == {**body, "id": created["id"]}
    assert api.employees.ok(f"/{created['id']}") == created
    assert created in api.employees.ok()


def test_each_record_gets_its_own_id(api):
    a, b = api.new_employee(), api.new_employee()
    assert a["id"] != b["id"]


def test_client_supplied_id_is_ignored(api):
    existing = api.employees.ok()[0]
    created = api.new_employee(id=existing["id"])
    assert created["id"] != existing["id"]
    assert api.employees.ok(f"/{existing['id']}") == existing


@pytest.mark.quirk
def test_identical_employees_are_both_stored(api):
    fields = {"organizationId": unused_ref(), "departmentId": unused_ref(), "name": unique()}
    a, b = api.new_employee(**fields), api.new_employee(**fields)
    assert a["id"] != b["id"]
    assert api.employees.ok(f"/department/{fields['departmentId']}") == [a, b]


def test_filter_by_department(api):
    department, other = unused_ref(), unused_ref()
    mine = [api.new_employee(departmentId=department) for _ in range(2)]
    api.new_employee(departmentId=other)
    assert api.employees.ok(f"/department/{department}") == mine


def test_filter_by_organization(api):
    organization = unused_ref()
    mine = [api.new_employee(organizationId=organization) for _ in range(2)]
    api.new_employee()
    assert api.employees.ok(f"/organization/{organization}") == mine


@pytest.mark.parametrize("kind", ["department", "organization"])
def test_filter_with_no_match_is_empty(api, kind):
    assert api.employees.ok(f"/{kind}/{unused_ref()}") == []


@pytest.mark.parametrize("kind", ["department", "organization"])
def test_filter_with_non_integer_is_rejected(api, kind):
    assert api.employees.get(f"/{kind}/abc").status_code == 400


@pytest.mark.quirk
@pytest.mark.parametrize("fields", [{}, {"age": None}])
def test_age_is_required(api, fields):
    body = {"organizationId": unused_ref(), "departmentId": unused_ref(), "name": unique(), **fields}
    assert api.employees.post(json=body).status_code == 400
    assert api.employees.ok(f"/department/{body['departmentId']}") == []


@pytest.mark.quirk
def test_name_and_position_are_optional(api):
    created = api.employees.create({"organizationId": unused_ref(), "departmentId": unused_ref(), "age": 1})
    assert created["name"] is None and created["position"] is None


@pytest.mark.quirk
@pytest.mark.parametrize("age", [-5, 0, 2147483647])
def test_age_is_not_range_checked(api, age):
    assert api.new_employee(age=age)["age"] == age


@pytest.mark.parametrize("age", [2147483648, "x"])
def test_unrepresentable_age_is_rejected(api, age):
    body = {"organizationId": unused_ref(), "departmentId": unused_ref(), "age": age}
    assert api.employees.post(json=body).status_code == 400


@pytest.mark.quirk
def test_values_are_coerced(api):
    organization, department = unused_ref(), unused_ref()
    created = api.new_employee(organizationId=str(organization), departmentId=str(department),
                               age=30.9, name=123)
    assert (created["organizationId"], created["departmentId"]) == (organization, department)
    assert (created["age"], created["name"]) == (30, "123")


def test_unknown_fields_are_dropped(api):
    assert set(api.new_employee(bogus=1)) == FIELDS


def test_empty_strings_and_unicode_are_kept(api):
    created = api.new_employee(name="", position="Ingénieur 工程师 " + "x" * 2000)
    assert api.employees.ok(f"/{created['id']}") == created
