"""Admin and member login, registration, passwords, and the unified login service."""
import pytest

from conftest import (ADMIN_PASSWORD, ADMIN_USERNAME, Service, failed, login_admin, login_member, ok,
                      phone, rejected, token_word)


def register_admin(anon, **fields):
    body = {"username": token_word(), "password": "secret-1", "email": "a@example.test",
            "nickName": token_word(), "note": "n", "icon": "i"}
    body.update(fields)
    return body, anon["admin"].post("/admin/register", json=body)


# -- admin login ---------------------------------------------------------------

def test_admin_login_returns_bearer_token(anon):
    data = anon["admin"].do("/admin/login", json={"username": ADMIN_USERNAME, "password": ADMIN_PASSWORD})
    assert data["token"] and data["tokenHead"].strip() == "Bearer"


@pytest.mark.parametrize("username,password", [(ADMIN_USERNAME, "wrong-password"), ("nobody-here", "x")])
def test_admin_login_refused(anon, username, password):
    failed(anon["admin"].post("/admin/login", json={"username": username, "password": password}))


def test_admin_login_requires_both_fields(anon):
    failed(anon["admin"].post("/admin/login", json={"username": "", "password": ""}), 404)


def test_admin_info(admin):
    data = admin.data("/admin/info")
    assert data["username"] == ADMIN_USERNAME
    assert data["roles"] and data["menus"]


def test_admin_registers_and_can_log_in(anon, http):
    body, response = register_admin(anon)
    created = ok(response)
    assert created["username"] == body["username"] and created["status"] == 1
    assert created["password"] != body["password"]
    assert login_admin(http, body["username"], body["password"]).token


@pytest.mark.quirk
def test_admin_register_returns_password_hash_to_anonymous_caller(anon):
    _, response = register_admin(anon)
    assert ok(response)["password"].startswith("$2a$")


def test_admin_register_duplicate_username(anon):
    body, response = register_admin(anon)
    ok(response)
    rejected(anon["admin"].post("/admin/register", json=body))


@pytest.mark.parametrize("fields", [{"username": ""}, {"password": ""}, {"email": "not-an-email"}])
def test_admin_register_validation(anon, fields):
    _, response = register_admin(anon, **fields)
    failed(response, 404)


def test_admin_account_lifecycle(anon, admin, http):
    body, response = register_admin(anon)
    ok(response)
    row = admin.find("/admin/list", "username", body["username"], keyword=body["username"])
    assert admin.data(f"/admin/{row['id']}")["nickName"] == body["nickName"]
    by_nick = admin.data("/admin/list", keyword=body["nickName"])["list"]
    assert [a["username"] for a in by_nick] == [body["username"]]

    def login(password):
        return anon["admin"].post("/admin/login", json={"username": body["username"], "password": password})

    update = {"username": body["username"], "nickName": "renamed", "password": "secret-2"}
    assert admin.do(f"/admin/update/{row['id']}", json=update) == 1
    assert admin.data(f"/admin/{row['id']}")["nickName"] == "renamed"
    failed(login("secret-1"))
    ok(login("secret-2"))

    assert admin.do(f"/admin/updateStatus/{row['id']}", params={"status": 0}) == 1
    failed(login("secret-2"))
    assert admin.do(f"/admin/updateStatus/{row['id']}", params={"status": 1}) == 1
    ok(login("secret-2"))

    assert admin.do(f"/admin/delete/{row['id']}") == 1
    assert admin.data("/admin/list", keyword=body["username"])["total"] == 0
    failed(login("secret-2"))


def test_admin_update_password(anon, admin, http):
    body, response = register_admin(anon)
    ok(response)
    change = {"username": body["username"], "oldPassword": body["password"], "newPassword": "secret-9"}
    assert admin.do("/admin/updatePassword", json=change) == 1
    login_admin(http, body["username"], "secret-9")


@pytest.mark.parametrize("change", [
    {"username": "", "oldPassword": "a", "newPassword": "b"},
    {"username": "no-such-admin", "oldPassword": "a", "newPassword": "b"},
    {"username": ADMIN_USERNAME, "oldPassword": "not-it", "newPassword": "b"},
])
def test_admin_update_password_errors(admin, change):
    failed(admin.post("/admin/updatePassword", json=change))


def test_admin_logout_invalidates_the_token(http):
    session = login_admin(http, ADMIN_USERNAME, ADMIN_PASSWORD)
    session.data("/brand/listAll")
    session.do("/admin/logout")
    failed(session.get("/brand/listAll"), 401)


# -- member accounts -------------------------------------------------------------

def test_member_register_login_and_info(member):
    info = member.info()
    assert info["username"] == member.username
    assert info["phone"] == member.telephone
    assert info["status"] == 1


@pytest.mark.quirk
def test_member_info_exposes_password_hash(member):
    assert member.info()["password"].startswith("$2a$")


@pytest.mark.quirk
def test_auth_code_is_returned_to_the_caller(anon):
    code = anon["portal"].data("/sso/getAuthCode", telephone=phone())
    assert len(code) == 6 and code.isdigit()


def test_member_register_wrong_code(anon):
    telephone = phone()
    code = anon["portal"].data("/sso/getAuthCode", telephone=telephone)
    wrong = "000000" if code != "000000" else "111111"
    failed(anon["portal"].post("/sso/register", data={
        "username": token_word(), "password": "p", "telephone": telephone, "authCode": wrong}))


@pytest.mark.parametrize("clash", ["username", "telephone"])
def test_member_register_duplicate(anon, member, clash):
    telephone = member.telephone if clash == "telephone" else phone()
    username = member.username if clash == "username" else token_word()
    code = anon["portal"].data("/sso/getAuthCode", telephone=telephone)
    failed(anon["portal"].post("/sso/register", data={
        "username": username, "password": "p", "telephone": telephone, "authCode": code}))


@pytest.mark.quirk
def test_member_register_missing_parameter(anon):
    rejected(anon["portal"].post("/sso/register", data={"username": token_word()}))


def test_member_login_failures(anon, member):
    failed(anon["portal"].post("/sso/login", data={"username": member.username, "password": "nope"}))
    failed(anon["portal"].post("/sso/login", data={"username": token_word(), "password": "nope"}))


def test_member_logout(member):
    member.do("/sso/logout")
    failed(member.get("/sso/info"), 401)


def test_member_change_password_with_code(anon, http, member):
    code = anon["portal"].data("/sso/getAuthCode", telephone=member.telephone)
    member.do("/sso/updatePassword",
              data={"telephone": member.telephone, "password": "changed-1", "authCode": code})
    login_member(http, member.username, "changed-1")
    failed(anon["portal"].post("/sso/login", data={"username": member.username, "password": member.password}))


def test_member_change_password_errors(anon, member):
    telephone = phone()
    code = anon["portal"].data("/sso/getAuthCode", telephone=telephone)
    failed(member.post("/sso/updatePassword", data={"telephone": telephone, "password": "x", "authCode": code}))
    failed(member.post("/sso/updatePassword",
                       data={"telephone": member.telephone, "password": "x", "authCode": "bad"}))


@pytest.mark.quirk
def test_forgotten_password_reset_requires_a_login(anon, member):
    code = anon["portal"].data("/sso/getAuthCode", telephone=member.telephone)
    failed(anon["portal"].post("/sso/updatePassword", data={
        "telephone": member.telephone, "password": "x", "authCode": code}), 401)


# -- unified login -----------------------------------------------------------------

def test_unified_login_admin(anon, http):
    data = anon["auth"].do("/auth/login", data={
        "clientId": "admin-app", "username": ADMIN_USERNAME, "password": ADMIN_PASSWORD})
    Service(http, "admin", data["token"]).data("/brand/listAll")


def test_unified_login_member(anon, http, member):
    data = anon["auth"].do("/auth/login", data={
        "clientId": "portal-app", "username": member.username, "password": member.password})
    assert Service(http, "portal", data["token"]).data("/sso/info")["username"] == member.username


def test_unified_login_unknown_client(anon):
    failed(anon["auth"].post("/auth/login", data={"clientId": "other", "username": "a", "password": "b"}))


@pytest.mark.parametrize("client_id", ["admin-app", "portal-app"])
def test_unified_login_bad_password(anon, client_id):
    failed(anon["auth"].post("/auth/login", data={
        "clientId": client_id, "username": token_word(), "password": "b"}))


# -- authentication boundary ---------------------------------------------------------

@pytest.mark.parametrize("path", [
    "/admin/info", "/admin/list", "/brand/listAll", "/product/list", "/order/list", "/coupon/list",
    "/role/listAll", "/menu/treeList", "/resource/listAll", "/sku/1", "/returnApply/list", "/orderSetting/1",
])
def test_admin_endpoints_require_login(anon, path):
    failed(anon["admin"].get(path), 401)
    failed(anon["admin"].request("GET", path, headers={"Authorization": "Bearer nonsense"}), 401)


@pytest.mark.parametrize("path", [
    "/sso/info", "/cart/list", "/member/address/list", "/member/coupon/list", "/order/list?status=-1",
    "/member/readHistory/list", "/member/attention/list", "/member/productCollection/list",
])
def test_member_endpoints_require_login(anon, path):
    failed(anon["portal"].get(path), 401)


def test_member_token_is_not_an_admin_token(http, member):
    failed(Service(http, "admin", member.token).get("/brand/listAll"), 401)


def test_admin_token_is_not_a_member_token(http, admin):
    failed(Service(http, "portal", admin.token).get("/cart/list"), 401)
