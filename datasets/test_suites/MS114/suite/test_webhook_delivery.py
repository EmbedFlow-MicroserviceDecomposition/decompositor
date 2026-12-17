"""Webhook delivery: product updates are POSTed to registered payload URLs (asynchronously).

Any product update in the system notifies every webhook registered for ON_PRODUCT_UPDATED, so each
test uses its own payload path and only checks that deliveries to that path happen (or not).
"""
import json
import time

import pytest

from async_support import (WEBHOOKS, create_product, deliveries, event_ids, retire_webhook, sink_path, sink_url,
                           update_product)
from conftest import settle, unique


@pytest.fixture
def hook(admin):
    created = []

    def make(**fields):
        path = sink_path()
        body = {"payloadUrl": sink_url(path), "contentType": "application/json", "isActive": True,
                "events": [{"id": event_ids(admin)["ON_PRODUCT_UPDATED"]}]}
        body.update(fields)
        r = admin.post(WEBHOOKS, json=body)
        assert r.status_code == 201, f"create webhook: {r.status_code}"
        created.append(r.json()["id"])
        return r.json()["id"], path

    yield make
    for webhook_id in created:
        retire_webhook(admin, webhook_id)


def touch_product(admin):
    product = create_product(admin, f"Hooked {unique('zk').replace('-', '')}")
    update_product(admin, product, price=11.0)
    return product


def test_product_update_is_delivered_as_json_post(admin, sink, hook):
    _, path = hook()
    touch_product(admin)
    got = settle(lambda: deliveries(sink, path), lambda d: d)
    assert got, "no delivery to the payload URL"
    assert got[0]["headers"].get("Content-Type", got[0]["headers"].get("content-type")) == "application/json"


def payloads(sink, path, product_id):
    """Delivered JSON bodies about one product (the delivered body is the product row after the change)."""
    found = []
    for d in deliveries(sink, path):
        try:
            body = json.loads(d["body"])
        except (ValueError, TypeError):
            continue
        if isinstance(body, dict) and body.get("id") == product_id:
            found.append(body)
    return found


def test_product_update_payload_describes_the_changed_product(admin, sink, hook):
    _, path = hook()
    product = create_product(admin, f"Hooked {unique('zk').replace('-', '')}", price=10.0)
    update_product(admin, product, name=product["name"] + " v2", price=11.5)
    got = settle(lambda: payloads(sink, path, product["id"]), lambda b: any(x.get("price") == 11.5 for x in b))
    body = next((x for x in got if x.get("price") == 11.5), None)
    assert body is not None, "no delivery describing the updated product"
    slug = product["body"]["slug"]
    assert body["name"] == product["name"] + " v2"
    assert (body["slug"], body["sku"], body["gtin"]) == (slug, slug, slug)
    assert body["is_published"] is True and body["is_featured"] is False
    assert body["is_allowed_to_order"] is True and body["is_visible_individually"] is True
    assert body["stock_tracking_enabled"] is False
    assert body["brand_id"] is None and body["parent_id"] is None and body["thumbnail_media_id"] is None
    assert body["dimension_unit"] == "CM"


def test_product_delete_is_delivered_as_unpublished(admin, sink, hook):
    _, path = hook()
    product = create_product(admin, f"Hooked {unique('zk').replace('-', '')}", price=12.0)
    assert admin.delete(f"/product/backoffice/products/{product['id']}").status_code == 204
    got = settle(lambda: payloads(sink, path, product["id"]), lambda b: any(x["is_published"] is False for x in b))
    body = next((x for x in got if x["is_published"] is False), None)
    assert body is not None, "no delivery for the deleted product"
    assert body["name"] == product["name"] and body["price"] == 12.0


def test_product_create_alone_is_not_delivered(admin, sink, hook):
    _, path = hook()
    product = create_product(admin, f"Hooked {unique('zk').replace('-', '')}")
    time.sleep(8)
    assert payloads(sink, path, product["id"]) == []


def test_no_delivery_without_a_registered_event(admin, sink, hook):
    _, path = hook(events=[])
    touch_product(admin)
    time.sleep(8)
    assert deliveries(sink, path) == []


def test_order_events_do_not_fire_on_product_update(admin, sink, hook):
    events = event_ids(admin)
    _, path = hook(events=[{"id": events["ON_ORDER_CREATED"]}, {"id": events["ON_ORDER_STATUS_UPDATED"]}])
    touch_product(admin)
    time.sleep(8)
    assert deliveries(sink, path) == []


@pytest.mark.quirk
def test_inactive_webhook_is_still_notified(admin, sink, hook):
    _, path = hook(isActive=False)
    touch_product(admin)
    assert settle(lambda: deliveries(sink, path), lambda d: d)


@pytest.mark.quirk
def test_webhook_with_secret_is_never_delivered(admin, sink, hook):
    # The signature header is built from raw HMAC bytes, which the HTTP client rejects.
    _, path = hook(secret="s3cr3t")
    touch_product(admin)
    time.sleep(10)
    assert deliveries(sink, path) == []


@pytest.mark.quirk
def test_webhook_cannot_be_deleted_after_a_delivery(admin, sink, hook):
    webhook_id, path = hook()
    touch_product(admin)
    assert settle(lambda: deliveries(sink, path), lambda d: d)
    time.sleep(2)
    r = admin.delete(f"{WEBHOOKS}/{webhook_id}")
    assert r.status_code == 400
