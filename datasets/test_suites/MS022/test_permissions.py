"""Roles, menus, resources and the authorization they drive."""
import pytest

from conftest import ALL, failed, login_admin, ok, token_word


def new_admin(anon, admin):
    body = {"username": token_word(), "password": "secret-1"}
    anon["admin"].do("/admin/register", json=body)
    return body, admin.find("/admin/list", "username", body["username"], keyword=body["username"])["id"]


def new_role(admin):
    name = token_word()
    assert admin.do("/role/create", json={"name": name, "description": "d", "status": 1}) == 1
    return admin.find("/role/list", "name", name, keyword=name)


def resource_by_url(admin, url):
    return admin.find("/resource/list", "url", url, urlKeyword=url)


def test_admin_without_role_is_forbidden(anon, admin, http):
    body, _ = new_admin(anon, admin)
    session = login_admin(http, body["username"], body["password"])
    for path in ("/brand/listAll", "/product/list", "/order/list", "/role/listAll", "/admin/list"):
        failed(session.get(path), 403)


@pytest.mark.quirk
def test_self_registered_admin_reaches_unregistered_admin_endpoints(anon, admin, http):
    body, _ = new_admin(anon, admin)
    login_admin(http, body["username"], body["password"]).data("/aliyun/oss/policy")


def test_role_grants_exactly_its_resources_after_login(anon, admin, http):
    body, admin_id = new_admin(anon, admin)
    role = new_role(admin)
    brand = resource_by_url(admin, "/brand/**")
    assert admin.do("/role/allocResource", params={"roleId": role["id"], "resourceIds": [brand["id"]]}) == 1
    assert [r["url"] for r in admin.data(f"/role/listResource/{role['id']}")] == ["/brand/**"]
    assert admin.do("/admin/role/update", params={"adminId": admin_id, "roleIds": [role["id"]]}) == 1
    assert [r["name"] for r in admin.data(f"/admin/role/{admin_id}")] == [role["name"]]

    session = login_admin(http, body["username"], body["password"])
    session.data("/brand/listAll")
    failed(session.get("/product/list"), 403)
    failed(session.post("/coupon/delete/999999999"), 403)

    assert admin.do("/role/delete", params={"ids": [role["id"]]}) == 1
    assert role["name"] not in [r["name"] for r in admin.data(f"/admin/role/{admin_id}") if r]


def test_assigning_roles_replaces_the_previous_ones(anon, admin):
    _, admin_id = new_admin(anon, admin)
    first, second = new_role(admin), new_role(admin)
    admin.do("/admin/role/update", params={"adminId": admin_id, "roleIds": [first["id"]]})
    admin.do("/admin/role/update", params={"adminId": admin_id, "roleIds": [second["id"]]})
    assert [r["name"] for r in admin.data(f"/admin/role/{admin_id}")] == [second["name"]]
    admin.do("/role/delete", params={"ids": [first["id"], second["id"]]})


def test_role_update_status_and_listing(admin):
    role = new_role(admin)
    assert role["adminCount"] == 0 and role["sort"] == 0
    name = token_word()
    assert admin.do(f"/role/update/{role['id']}", json={"name": name}) == 1
    assert admin.do(f"/role/updateStatus/{role['id']}", params={"status": 0}) == 1
    row = admin.find("/role/list", "name", name, keyword=name)
    assert row["status"] == 0 and row["description"] == "d"
    assert any(r["name"] == name for r in admin.data("/role/listAll"))
    admin.do("/role/delete", params={"ids": [role["id"]]})
    assert admin.data("/role/list", keyword=name)["total"] == 0


def new_menu(admin, parent=0):
    title = token_word()
    assert admin.do("/menu/create", json={"parentId": parent, "title": title, "name": title,
                                          "icon": "i", "sort": 0, "hidden": 0}) == 1
    return admin.find(f"/menu/list/{parent}", "title", title)


def test_menu_tree_and_crud(admin):
    parent = new_menu(admin)
    child = new_menu(admin, parent["id"])
    assert parent["level"] == 0 and child["level"] == 1
    node = next(m for m in admin.data("/menu/treeList") if m["id"] == parent["id"])
    assert [c["title"] for c in node["children"]] == [child["title"]]
    assert admin.data(f"/menu/{child['id']}")["title"] == child["title"]

    renamed = token_word()
    assert admin.do(f"/menu/update/{child['id']}", json=dict(child, title=renamed)) == 1
    assert admin.data(f"/menu/{child['id']}")["title"] == renamed
    assert admin.do(f"/menu/updateHidden/{child['id']}", params={"hidden": 1}) == 1
    assert admin.data(f"/menu/{child['id']}")["hidden"] == 1

    assert admin.do(f"/menu/delete/{child['id']}") == 1
    assert admin.do(f"/menu/delete/{parent['id']}") == 1
    assert admin.data(f"/menu/{parent['id']}") is None


def test_allocated_menus_appear_in_admin_info(anon, admin, http):
    body, admin_id = new_admin(anon, admin)
    role, menu = new_role(admin), new_menu(admin)
    info_resource = resource_by_url(admin, "/admin/info")
    assert admin.do("/role/allocMenu", params={"roleId": role["id"], "menuIds": [menu["id"]]}) == 1
    assert [m["title"] for m in admin.data(f"/role/listMenu/{role['id']}")] == [menu["title"]]
    admin.do("/role/allocResource", params={"roleId": role["id"], "resourceIds": [info_resource["id"]]})
    admin.do("/admin/role/update", params={"adminId": admin_id, "roleIds": [role["id"]]})
    info = login_admin(http, body["username"], body["password"]).data("/admin/info")
    assert info["username"] == body["username"]
    assert [m["title"] for m in info["menus"]] == [menu["title"]]
    assert info["roles"] == [role["name"]]
    admin.do("/role/delete", params={"ids": [role["id"]]})
    admin.do(f"/menu/delete/{menu['id']}")


def test_resource_category_crud(admin):
    name = token_word()
    assert admin.do("/resourceCategory/create", json={"name": name, "sort": 0}) == 1
    row = next(c for c in admin.data("/resourceCategory/listAll") if c["name"] == name)
    renamed = token_word()
    assert admin.do(f"/resourceCategory/update/{row['id']}", json={"name": renamed}) == 1
    assert renamed in [c["name"] for c in admin.data("/resourceCategory/listAll")]
    assert admin.do(f"/resourceCategory/delete/{row['id']}") == 1
    assert renamed not in [c["name"] for c in admin.data("/resourceCategory/listAll")]


def test_resource_crud_and_filters(admin):
    # The URL matches no real route, so it never changes who may call what.
    name, url = token_word(), f"/zz-{token_word()}/**"
    assert admin.do("/resource/create", json={"name": name, "url": url, "categoryId": 1}) == 1
    row = resource_by_url(admin, url)
    assert admin.data(f"/resource/{row['id']}")["name"] == name
    assert [r["url"] for r in admin.data("/resource/list", nameKeyword=name)["list"]] == [url]
    assert any(r["url"] == url for r in admin.data("/resource/listAll"))
    assert url in [r["url"] for r in admin.data("/resource/list", categoryId=1, pageSize=ALL)["list"]]
    assert any(k.endswith(url) for k in admin.data("/resource/initPathResourceMap"))

    renamed = token_word()
    assert admin.do(f"/resource/update/{row['id']}", json={"name": renamed}) == 1
    assert admin.data(f"/resource/{row['id']}")["name"] == renamed
    assert admin.do(f"/resource/delete/{row['id']}") == 1
    assert admin.data(f"/resource/{row['id']}") is None
    assert not any(k.endswith(url) for k in admin.data("/resource/initPathResourceMap"))


def test_member_levels(admin):
    defaults = admin.data("/memberLevel/list", defaultStatus=1)
    others = admin.data("/memberLevel/list", defaultStatus=0)
    assert defaults and all(level["defaultStatus"] == 1 for level in defaults)
    assert others and all(level["defaultStatus"] == 0 for level in others)


def test_new_member_gets_the_default_level(admin, member):
    default = admin.data("/memberLevel/list", defaultStatus=1)[0]
    assert member.info()["memberLevelId"] == default["id"]
