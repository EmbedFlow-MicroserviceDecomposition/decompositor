"""Backoffice webhook registrations and the event catalogue."""
import pytest

from async_support import DEAD_URL, EVENTS, WEBHOOKS, event_ids, list_webhook, retire_webhook
from conftest import unique

EVENT_NAMES = {"ON_PRODUCT_UPDATED", "ON_ORDER_CREATED", "ON_ORDER_STATUS_UPDATED"}


@pytest.fixture
def webhooks(admin):
    """Create webhooks that are removed (or retired) after the test."""
    created = []

    def make(**fields):
        body = {"payloadUrl": f"{DEAD_URL}/{unique('h')}", "secret": "s", "contentType": "application/json",
                "isActive": True, "events": []}
        body.update(fields)
        r = admin.post(WEBHOOKS, json=body)
        assert r.status_code == 201, f"create webhook: {r.status_code}"
        created.append(r.json()["id"])
        return r.json()

    yield make
    for webhook_id in created:
        retire_webhook(admin, webhook_id)


def test_event_catalogue(admin):
    events = admin.ok(EVENTS)
    assert {e["name"] for e in events} == EVENT_NAMES
    assert len(events) == 3
    listed = [e["id"] for e in events]
    assert listed == sorted(listed, reverse=True)


def test_event_catalogue_requires_admin(anonymous, customer):
    assert anonymous.get(EVENTS).status_code == 401
    assert customer.get(EVENTS).status_code == 403


def test_create_webhook_returns_registration_without_secret(admin, webhooks):
    events = event_ids(admin)
    url = f"{DEAD_URL}/{unique('h')}"
    created = webhooks(payloadUrl=url, secret="top-secret", contentType="application/json", isActive=True,
                       events=[{"id": events["ON_PRODUCT_UPDATED"]}, {"id": events["ON_ORDER_CREATED"]}])
    assert isinstance(created["id"], int)
    assert created["payloadUrl"] == url
    assert created["contentType"] == "application/json"
    assert created["isActive"] is True
    assert created["secret"] is None
    assert sorted(e["id"] for e in created["events"]) == sorted(
        [events["ON_PRODUCT_UPDATED"], events["ON_ORDER_CREATED"]])


def test_created_webhook_is_listed(admin, webhooks):
    url = f"{DEAD_URL}/{unique('h')}"
    created = webhooks(payloadUrl=url, contentType="application/json", isActive=False)
    listed = list_webhook(admin, created["id"])
    assert listed == {"id": created["id"], "payloadUrl": url, "contentType": "application/json", "isActive": False}


def test_list_is_newest_first(admin, webhooks):
    first = webhooks()
    second = webhooks()
    order = [w["id"] for w in admin.ok(WEBHOOKS)]
    assert order.index(second["id"]) < order.index(first["id"])
    assert order == sorted(order, reverse=True)


def test_paging(admin, webhooks):
    webhooks()
    webhooks()
    page = admin.ok(f"{WEBHOOKS}/paging", params={"pageNo": 0, "pageSize": 1})
    assert page["pageNo"] == 0 and page["pageSize"] == 1
    assert len(page["webhooks"]) == 1
    assert page["totalElements"] >= 2
    assert page["totalPages"] == page["totalElements"]
    assert page["last"] is False
    last = admin.ok(f"{WEBHOOKS}/paging", params={"pageNo": page["totalPages"] - 1, "pageSize": 1})
    assert last["last"] is True and len(last["webhooks"]) == 1


def test_paging_defaults(admin, webhooks):
    webhooks()
    page = admin.ok(f"{WEBHOOKS}/paging")
    assert page["pageNo"] == 0 and page["pageSize"] == 10
    assert len(page["webhooks"]) == min(10, page["totalElements"])
    assert page["webhooks"][0]["id"] == admin.ok(WEBHOOKS)[0]["id"]


def test_delete_webhook(admin, webhooks):
    created = webhooks(events=[{"id": event_ids(admin)["ON_ORDER_STATUS_UPDATED"]}])
    assert admin.delete(f"{WEBHOOKS}/{created['id']}").status_code == 204
    assert list_webhook(admin, created["id"]) is None
    assert admin.delete(f"{WEBHOOKS}/{created['id']}").status_code == 404


@pytest.mark.parametrize("method", ["GET", "PUT", "DELETE"])
def test_unknown_webhook_is_not_found(admin, method):
    kw = {"json": {"payloadUrl": DEAD_URL}} if method == "PUT" else {}
    r = admin.request(method, f"{WEBHOOKS}/987654321", **kw)
    assert r.status_code == 404
    assert r.json()["detail"] == "WEBHOOK_NOT_FOUND"


def test_create_with_unknown_event_is_not_found(admin):
    url = f"{DEAD_URL}/{unique('h')}"
    r = admin.post(WEBHOOKS, json={"payloadUrl": url, "isActive": True, "events": [{"id": 987654}]})
    assert r.status_code == 404
    assert r.json()["detail"] == "EVENT_NOT_FOUND"
    for w in admin.ok(WEBHOOKS):
        if w["payloadUrl"] == url:
            retire_webhook(admin, w["id"])


@pytest.mark.quirk
def test_create_with_unknown_event_still_stores_webhook(admin):
    url = f"{DEAD_URL}/{unique('h')}"
    r = admin.post(WEBHOOKS, json={"payloadUrl": url, "isActive": True, "events": [{"id": 987654}]})
    assert r.status_code == 404
    stored = [w for w in admin.ok(WEBHOOKS) if w["payloadUrl"] == url]
    for w in stored:
        retire_webhook(admin, w["id"])
    assert len(stored) == 1


def test_create_without_payload_url_is_rejected(admin):
    r = admin.post(WEBHOOKS, json={"isActive": True, "events": []})
    assert r.status_code == 400


def test_create_with_only_payload_url(admin, webhooks):
    created = webhooks(payloadUrl=f"{DEAD_URL}/{unique('h')}", secret=None, contentType=None, isActive=None)
    assert created["contentType"] is None and created["isActive"] is None and created["events"] == []


@pytest.mark.quirk
def test_get_by_id_is_a_server_error(admin, webhooks):
    created = webhooks()
    assert admin.get(f"{WEBHOOKS}/{created['id']}").status_code == 500


@pytest.mark.quirk
def test_update_reports_server_error_but_changes_fields(admin, webhooks):
    created = webhooks(contentType="application/json", isActive=True)
    url = f"{DEAD_URL}/{unique('h')}"
    r = admin.put(f"{WEBHOOKS}/{created['id']}",
                  json={"payloadUrl": url, "contentType": "text/plain", "isActive": False, "events": []})
    assert r.status_code == 500
    listed = list_webhook(admin, created["id"])
    assert listed["payloadUrl"] == url
    assert listed["isActive"] is False
    # The content type is never changed by an update.
    assert listed["contentType"] == "application/json"


def test_webhook_admin_requires_admin(anonymous, customer):
    assert anonymous.get(WEBHOOKS).status_code == 401
    assert customer.get(WEBHOOKS).status_code == 403
    assert customer.get(f"{WEBHOOKS}/paging").status_code == 403
    assert customer.post(WEBHOOKS, json={"payloadUrl": DEAD_URL}).status_code == 403
    assert anonymous.post(WEBHOOKS, json={"payloadUrl": DEAD_URL}).status_code in (401, 403)
    assert customer.delete(f"{WEBHOOKS}/987654321").status_code == 403
