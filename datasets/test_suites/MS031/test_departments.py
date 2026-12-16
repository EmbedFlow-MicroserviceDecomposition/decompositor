"""Departments, including the department to employee calls."""
import pytest

from conftest import unique, unused_ref

FIELDS = {"id", "organizationId", "name", "employees"}


def as_nested(employee):
    """An employee as other resources embed it."""
    return {k: employee[k] for k in ("id", "name", "age", "position")}


def find(departments, department_id):
    return next(d for d in departments if d["id"] == department_id)


def test_seed_departments_belong_to_seed_organizations(api):
    for org in api.organizations.ok():
        if org["name"] in ("Microsoft", "Oracle"):
            names = {d["name"] for d in api.departments.ok(f"/organization/{org['id']}")}
            assert {"Development", "Operations"} <= names


def test_create_returns_record_and_it_can_be_read(api):
    organization, name = unused_ref(), unique()
    created = api.departments.create({"organizationId": organization, "name": name})
    assert set(created) == FIELDS
    assert created == {"id": created["id"], "organizationId": organization, "name": name, "employees": []}
    assert api.departments.ok(f"/{created['id']}") == created
    assert created in api.departments.ok()


def test_client_supplied_id_is_ignored(api):
    first = api.departments.ok()[0]["id"]
    assert api.new_department(id=first)["id"] != first


@pytest.mark.quirk
def test_name_is_optional(api):
    assert api.new_department(name=None)["name"] is None


def test_filter_by_organization(api):
    organization = unused_ref()
    mine = [api.new_department(organizationId=organization) for _ in range(2)]
    api.new_department()
    assert api.departments.ok(f"/organization/{organization}") == mine


@pytest.mark.parametrize("suffix", ["", "/with-employees"])
def test_filter_with_no_match_is_empty(api, suffix):
    assert api.departments.ok(f"/organization/{unused_ref()}{suffix}") == []


@pytest.mark.parametrize("suffix", ["", "/with-employees"])
def test_filter_with_non_integer_is_rejected(api, suffix):
    assert api.departments.get(f"/organization/abc{suffix}").status_code == 400


@pytest.mark.parametrize("body", [{"organizationId": "abc"}, {"organizationId": 1, "employees": [{"name": "x"}]}])
def test_invalid_field_is_rejected(api, body):
    assert api.departments.post(json=body).status_code == 400


def test_with_employees_collects_each_departments_employees(api):
    organization = unused_ref()
    staffed = api.new_department(organizationId=organization)
    empty = api.new_department(organizationId=organization)
    employees = [api.new_employee(departmentId=staffed["id"], organizationId=organization) for _ in range(2)]
    result = api.departments.ok(f"/organization/{organization}/with-employees")
    assert result == [{**staffed, "employees": [as_nested(e) for e in employees]}, empty]


@pytest.mark.quirk
def test_employees_are_matched_by_department_only(api):
    department = api.new_department()
    outsider = api.new_employee(departmentId=department["id"], organizationId=unused_ref())
    result = api.departments.ok(f"/organization/{department['organizationId']}/with-employees")
    assert result[0]["employees"] == [as_nested(outsider)]


@pytest.mark.quirk
def test_plain_reads_show_employees_only_after_with_employees(api):
    department = api.new_department()
    path = f"/organization/{department['organizationId']}"
    first = api.new_employee(departmentId=department["id"])
    assert api.departments.ok(f"/{department['id']}")["employees"] == []
    assert api.departments.ok(path)[0]["employees"] == []

    api.departments.ok(path + "/with-employees")
    second = api.new_employee(departmentId=department["id"])
    # The stored copy stays stale until with-employees is called again.
    stale = [as_nested(first)]
    assert api.departments.ok(f"/{department['id']}")["employees"] == stale
    assert api.departments.ok(path)[0]["employees"] == stale
    assert find(api.departments.ok(), department["id"])["employees"] == stale

    api.departments.ok(path + "/with-employees")
    assert api.departments.ok(f"/{department['id']}")["employees"] == [as_nested(first), as_nested(second)]


@pytest.mark.quirk
def test_posted_employees_are_stored_until_overwritten(api):
    fake = {"id": 9, "name": "Nobody", "age": 1, "position": "None"}
    department = api.new_department(employees=[fake])
    assert department["employees"] == [fake]
    assert api.departments.ok(f"/{department['id']}")["employees"] == [fake]
    result = api.departments.ok(f"/organization/{department['organizationId']}/with-employees")
    assert result[0]["employees"] == []


@pytest.mark.quirk
def test_null_employees_is_kept(api):
    assert api.new_department(employees=None)["employees"] is None
