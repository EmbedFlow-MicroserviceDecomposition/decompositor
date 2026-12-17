"""Tax: tax classes (ADMIN CRUD and paging)."""
import pytest

from conftest import unique

CLASSES = "/tax/backoffice/tax-classes"


@pytest.fixture
def cleanup(admin):
    paths = []
    yield paths
    for path in reversed(paths):
        admin.delete(path)


def create_class(admin, cleanup, name=None):
    name = name or unique("Tax")
    r = admin.post(CLASSES, json={"id": "new", "name": name})
    assert r.status_code == 201, f"create tax class: {r.status_code}"
    cleanup.append(f"{CLASSES}/{r.json()['id']}")
    return r.json()


def test_seeded_vat_class_exists(admin):
    names = [c["name"] for c in admin.ok(CLASSES)]
    assert "Value Added Tax (VAT)" in names


def test_create_tax_class_and_read_back(admin, cleanup):
    name = unique("Tax")
    created = create_class(admin, cleanup, name)
    assert created["name"] == name
    assert admin.ok(f"{CLASSES}/{created['id']}") == created
    assert created in admin.ok(CLASSES)


def test_tax_class_list_is_sorted_by_name(admin, cleanup):
    prefix = unique("Tax")
    b = create_class(admin, cleanup, f"{prefix} B")
    a = create_class(admin, cleanup, f"{prefix} A")
    ids = [c["id"] for c in admin.ok(CLASSES)]
    assert ids.index(a["id"]) < ids.index(b["id"])


def test_tax_class_validation_and_duplicates(admin, cleanup):
    existing = create_class(admin, cleanup)
    assert admin.post(CLASSES, json={"id": "new", "name": existing["name"]}).status_code == 400
    assert admin.post(CLASSES, json={"id": "new", "name": ""}).status_code == 400
    assert admin.post(CLASSES, json={"id": "new", "name": "x" * 451}).status_code == 400
    assert admin.post(CLASSES, json={"name": unique("Tax")}).status_code == 400
    assert [c["name"] for c in admin.ok(CLASSES)].count(existing["name"]) == 1


@pytest.mark.quirk
def test_tax_class_name_uniqueness_is_case_sensitive(admin, cleanup):
    existing = create_class(admin, cleanup)
    r = admin.post(CLASSES, json={"id": "new", "name": existing["name"].upper()})
    assert r.status_code == 201
    cleanup.append(f"{CLASSES}/{r.json()['id']}")


def test_update_tax_class(admin, cleanup):
    created = create_class(admin, cleanup)
    other = create_class(admin, cleanup)
    new_name = unique("Renamed")
    assert admin.put(f"{CLASSES}/{created['id']}", json={"id": "x", "name": new_name}).status_code == 204
    assert admin.ok(f"{CLASSES}/{created['id']}") == {"id": created["id"], "name": new_name}
    # Same name again is fine; another class's name is not.
    assert admin.put(f"{CLASSES}/{created['id']}", json={"id": "x", "name": new_name}).status_code == 204
    assert admin.put(f"{CLASSES}/{created['id']}", json={"id": "x", "name": other["name"]}).status_code == 400
    assert admin.put(f"{CLASSES}/987654321", json={"id": "x", "name": unique("Tax")}).status_code == 404


def test_delete_tax_class(admin):
    created = create_class(admin, [])
    assert admin.delete(f"{CLASSES}/{created['id']}").status_code == 204
    assert admin.get(f"{CLASSES}/{created['id']}").status_code == 404
    assert created["id"] not in [c["id"] for c in admin.ok(CLASSES)]
    assert admin.delete(f"{CLASSES}/{created['id']}").status_code == 404


def test_tax_class_paging(admin, cleanup):
    for _ in range(3):
        create_class(admin, cleanup)
    page = admin.ok(f"{CLASSES}/paging", params={"pageNo": 0, "pageSize": 2})
    assert (page["pageNo"], page["pageSize"]) == (0, 2)
    assert len(page["taxClassContent"]) == 2
    assert page["totalElements"] >= 4
    assert page["totalPages"] == -(-page["totalElements"] // 2)
    assert page["isLast"] is False
    default = admin.ok(f"{CLASSES}/paging")
    assert (default["pageNo"], default["pageSize"]) == (0, 10)
    beyond = admin.ok(f"{CLASSES}/paging", params={"pageNo": 100000, "pageSize": 10})
    assert beyond["taxClassContent"] == [] and beyond["isLast"] is True


def test_tax_class_endpoints_require_admin(anonymous, customer):
    assert anonymous.get(CLASSES).status_code == 401
    assert customer.get(CLASSES).status_code == 403
    assert customer.get(f"{CLASSES}/paging").status_code == 403
    assert customer.post(CLASSES, json={"id": "x", "name": unique("Tax")}).status_code == 403
    assert customer.put(f"{CLASSES}/1", json={"id": "x", "name": unique("Tax")}).status_code == 403
    assert customer.delete(f"{CLASSES}/1").status_code == 403
