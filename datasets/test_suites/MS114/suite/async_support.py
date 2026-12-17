"""Helpers for the rating, media, search and webhook tests."""
import struct
import time
import zlib

from conftest import ADMIN_PASSWORD, ADMIN_USER, Client, WEBHOOK_SINK_TARGET, fetch_token, settle, unique

SEARCH = "/search/storefront/catalog-search"
SUGGEST = "/search/storefront/search_suggest"
WEBHOOKS = "/webhook/backoffice/webhooks"
EVENTS = "/webhook/backoffice/events"
# A payload URL that refuses connections, used to retire webhooks that cannot be deleted.
DEAD_URL = "http://127.0.0.1:1/retired"


def fresh_admin(http):
    return Client(http, fetch_token(http, ADMIN_USER, ADMIN_PASSWORD), ADMIN_USER, ADMIN_PASSWORD)


def png_bytes(width=2, height=2, rgb=(200, 30, 30)):
    """A small valid PNG image."""
    raw = b"".join(b"\x00" + bytes(rgb) * width for _ in range(height))

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")


def create_brand(admin):
    token = unique("zb").replace("-", "")  # a single search token, e.g. zb3f9a2c1d0e
    r = admin.post("/product/backoffice/brands", json={"name": token, "slug": token, "isPublish": True})
    assert r.status_code == 201, f"create brand: {r.status_code}"
    return r.json()


def create_category(admin):
    name = unique("zc").replace("-", "")
    r = admin.post("/product/backoffice/categories",
                   json={"name": name, "slug": name, "isPublish": True, "displayOrder": 0})
    assert r.status_code == 201, f"create category: {r.status_code}"
    return r.json()


def product_body(name, slug, price=10.0, published=True, brand_id=None, category_ids=()):
    return {
        "name": name, "slug": slug, "price": price, "brandId": brand_id, "categoryIds": list(category_ids),
        "isAllowedToOrder": True, "isPublished": published, "isFeatured": False, "isVisibleIndividually": True,
        "stockTrackingEnabled": False, "sku": slug, "gtin": slug,
        "weight": 1.0, "length": 1.0, "width": 1.0, "height": 1.0, "dimensionUnit": "CM",
        "productImageIds": [], "variations": [], "productOptionValueDisplays": [], "relatedProductIds": [],
        # The product update API requires at least one option value that references an existing option.
        "productOptionValues": [],
    }


def color_option_id(admin):
    options = admin.ok("/product/backoffice/product-options")
    return next(o["id"] for o in options if o["name"] == "Color")


def create_product(admin, name, price=10.0, published=True, brand_id=None, category_ids=()):
    slug = unique("zp")
    body = product_body(name, slug, price, published, brand_id, category_ids)
    r = admin.post("/product/backoffice/products", json=body)
    assert r.status_code == 201, f"create product: {r.status_code}"
    product = r.json()
    product["body"] = body
    return product


def update_product(admin, product, **changes):
    body = dict(product["body"])
    body.update(changes)
    body["productOptionValues"] = [{"productOptionId": color_option_id(admin), "displayType": "text",
                                    "displayOrder": 1, "value": ["Red"]}]
    r = admin.put(f"/product/backoffice/products/{product['id']}", json=body)
    assert r.status_code == 204, f"update product: {r.status_code}"
    product["body"] = body


def search(client, **params):
    r = client.get(SEARCH, params=params)
    assert r.status_code == 200, f"search: {r.status_code}"
    return r.json()


def ids(result):
    return [p["id"] for p in result["products"]]


def settle_search(client, keyword, done, **params):
    return settle(lambda: search(client, keyword=keyword, **params), done)


def quiet_search(client, keyword, wait=8.0):
    """Search after giving the index time to (wrongly) pick up a change."""
    time.sleep(wait)
    return search(client, keyword=keyword)


def suggestions(client, keyword):
    r = client.get(SUGGEST, params={"keyword": keyword})
    assert r.status_code == 200, f"suggest: {r.status_code}"
    return [p["name"] for p in r.json()["productNames"]]


def sink_path():
    return "/" + unique("wh")


def sink_url(path):
    return WEBHOOK_SINK_TARGET + path


def deliveries(sink, path):
    r = sink.get("/")
    assert r.status_code == 200
    return [d for d in r.json() if d["path"] == path]


def event_ids(admin):
    return {e["name"]: e["id"] for e in admin.ok(EVENTS)}


def retire_webhook(admin, webhook_id):
    """Delete a webhook; if the system refuses, point it at an unreachable URL and deactivate it."""
    r = admin.delete(f"{WEBHOOKS}/{webhook_id}")
    if r.status_code not in (204, 404):
        admin.put(f"{WEBHOOKS}/{webhook_id}", json={"payloadUrl": DEAD_URL, "isActive": False, "events": []})


def list_webhook(admin, webhook_id):
    return next((w for w in admin.ok(WEBHOOKS) if w["id"] == webhook_id), None)
