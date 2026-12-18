"""Records with a missing reference break queries for everyone until the services restart."""
import pytest

from conftest import unused_ref

pytestmark = [pytest.mark.destructive, pytest.mark.quirk]


def test_employee_without_department_breaks_department_queries(api):
    department = api.new_department()
    api.new_employee(departmentId=None)
    assert api.employees.get(f"/department/{unused_ref()}").status_code == 500
    assert api.departments.get(
        f"/organization/{department['organizationId']}/with-employees").status_code == 500


def test_employee_without_organization_breaks_organization_queries(api):
    org = api.new_organization()
    api.new_employee(organizationId=None)
    assert api.employees.get(f"/organization/{unused_ref()}").status_code == 500
    assert api.organizations.get(f"/{org['id']}/with-employees").status_code == 500


def test_department_without_organization_breaks_organization_queries(api):
    org = api.new_organization()
    api.departments.create({})
    assert api.departments.get(f"/organization/{unused_ref()}").status_code == 500
    for view in ("with-departments", "with-departments-and-employees"):
        assert api.organizations.get(f"/{org['id']}/{view}").status_code == 500
