"""Organizations, including the calls to departments and employees."""
import pytest

from conftest import unique, unused_ref
from test_departments import as_nested

FIELDS = {"id", "name", "address", "departments", "employees"}
VIEWS = ["with-departments", "with-employees", "with-departments-and-employees"]


def nested_department(department, employees=()):
    """A department as an organization embeds it."""
    return {"id": department["id"], "name": department["name"],
            "employees": [as_nested(e) for e in employees]}


def build(api):
    """One organization, a staffed and an empty department, and one employee in no department."""
    org = api.new_organization()
    staffed = api.new_department(organizationId=org["id"])
    empty = api.new_department(organizationId=org["id"])
    members = [api.new_employee(organizationId=org["id"], departmentId=staffed["id"]) for _ in range(2)]
    loose = api.new_employee(organizationId=org["id"])
    return org, staffed, empty, members, loose


def test_seed_organizations_are_listed(api):
    listed = {(o["name"], o["address"]) for o in api.organizations.ok()}
    assert {("Microsoft", "Redmond, Washington, USA"),
            ("Oracle", "Redwood City, California, USA")} <= listed


def test_create_returns_record_and_it_can_be_read(api):
    name, address = unique(), unique()
    created = api.organizations.create({"name": name, "address": address})
    assert set(created) == FIELDS
    assert created == {"id": created["id"], "name": name, "address": address,
                       "departments": [], "employees": []}
    assert api.organizations.ok(f"/{created['id']}") == created
    assert created in api.organizations.ok()


def test_client_supplied_id_is_ignored(api):
    first = api.organizations.ok()[0]["id"]
    assert api.new_organization(id=first)["id"] != first


@pytest.mark.quirk
def test_empty_organization_is_accepted(api):
    created = api.organizations.create({})
    assert created["name"] is None and created["address"] is None


@pytest.mark.parametrize("view", VIEWS)
def test_view_of_new_organization_is_empty(api, view):
    org = api.new_organization()
    assert api.organizations.ok(f"/{org['id']}/{view}") == org


@pytest.mark.quirk
@pytest.mark.parametrize("view", VIEWS)
def test_view_of_unknown_organization_is_server_error(api, view):
    assert api.organizations.get(f"/{unused_ref()}/{view}").status_code == 500


@pytest.mark.parametrize("view", VIEWS)
def test_view_with_non_integer_id_is_rejected(api, view):
    assert api.organizations.get(f"/abc/{view}").status_code == 400


def test_with_departments(api):
    org, staffed, empty, _, _ = build(api)
    result = api.organizations.ok(f"/{org['id']}/with-departments")
    assert result == {**org, "departments": [nested_department(staffed), nested_department(empty)]}


def test_with_employees_includes_those_outside_any_department(api):
    org, _, _, members, loose = build(api)
    result = api.organizations.ok(f"/{org['id']}/with-employees")
    assert result == {**org, "employees": [as_nested(e) for e in members + [loose]]}


def test_with_departments_and_employees(api):
    org, staffed, empty, members, _ = build(api)
    result = api.organizations.ok(f"/{org['id']}/with-departments-and-employees")
    assert result == {**org, "departments": [nested_department(staffed, members), nested_department(empty)]}


def test_views_exclude_other_organizations(api):
    mine, other = build(api), build(api)
    result = api.organizations.ok(f"/{mine[0]['id']}/with-departments-and-employees")
    ids = {d["id"] for d in result["departments"]}
    assert ids == {mine[1]["id"], mine[2]["id"]}
    result = api.organizations.ok(f"/{other[0]['id']}/with-employees")
    assert {e["id"] for e in result["employees"]} == {e["id"] for e in other[3] + [other[4]]}


def test_views_pick_up_records_added_later(api):
    org = api.new_organization()
    api.organizations.ok(f"/{org['id']}/with-departments-and-employees")
    department = api.new_department(organizationId=org["id"])
    employee = api.new_employee(organizationId=org["id"], departmentId=department["id"])
    result = api.organizations.ok(f"/{org['id']}/with-departments-and-employees")
    assert result["departments"] == [nested_department(department, [employee])]


@pytest.mark.quirk
def test_with_departments_employees_depend_on_earlier_department_calls(api):
    org, staffed, empty, members, _ = build(api)
    path = f"/{org['id']}/with-departments"
    assert api.organizations.ok(path)["departments"][0]["employees"] == []
    api.departments.ok(f"/organization/{org['id']}/with-employees")
    assert api.organizations.ok(path)["departments"] == [
        nested_department(staffed, members), nested_department(empty)]


@pytest.mark.quirk
def test_fetched_data_is_remembered_on_the_organization(api):
    org, staffed, empty, members, loose = build(api)
    path = f"/{org['id']}"
    assert api.organizations.ok(path) == org

    api.organizations.ok(path + "/with-departments-and-employees")
    departments = [nested_department(staffed, members), nested_department(empty)]
    assert api.organizations.ok(path) == {**org, "departments": departments}

    api.organizations.ok(path + "/with-employees")
    full = {**org, "departments": departments, "employees": [as_nested(e) for e in members + [loose]]}
    assert api.organizations.ok(path) == full
    assert full in api.organizations.ok()

    # Records added afterwards do not appear on plain reads.
    api.new_employee(organizationId=org["id"], departmentId=staffed["id"])
    api.new_department(organizationId=org["id"])
    assert api.organizations.ok(path) == full


@pytest.mark.quirk
def test_posted_departments_are_stored_until_overwritten(api):
    fake = {"id": 77, "name": "Ghost", "employees": []}
    org = api.new_organization(departments=[fake], employees=None)
    assert org["departments"] == [fake] and org["employees"] is None
    assert api.organizations.ok(f"/{org['id']}") == org
    assert api.organizations.ok(f"/{org['id']}/with-departments")["departments"] == []
