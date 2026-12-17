"""Shared fixtures and builders for the purchase-flow tests (cart, order, payment, promotion, inventory)."""
import pytest

from conftest import settle, unique

UNKNOWN_ID = 987654321
# Some operations depend on other parts of the shop. After a burst of failing calls the system may
# refuse them with a server error for up to a minute, so calls whose expected outcome is not a server
# error are retried until they stop failing that way.
RECOVERY_TIMEOUT = 120


def call(client, method, path, **kw):
    """Make a request, retrying while it answers with a server error."""
    return settle(lambda: client.request(method, path, **kw), lambda r: r.status_code < 500,
                  timeout=RECOVERY_TIMEOUT, interval=3)


def ok(client, path, **kw):
    r = call(client, "GET", path, **kw)
    assert r.status_code == 200, f"GET {path}: {r.status_code}"
    return r.json()


def create_brand(admin):
    s = unique("pbrand")
    r = admin.post("/product/backoffice/brands", json={"name": f"Brand {s}", "slug": s, "isPublish": True})
    assert r.status_code == 201, f"create brand: {r.status_code}"
    return r.json()


def create_product(admin, price=10.0, brand_id=None, **fields):
    """Create an orderable, published product owned by the test."""
    s = unique("pprod")
    body = {"name": f"Product {s}", "slug": s, "sku": s, "gtin": s, "price": price, "brandId": brand_id,
            "isAllowedToOrder": True, "isPublished": True, "isFeatured": False, "isVisibleIndividually": True,
            "stockTrackingEnabled": True, "length": 2, "width": 1, "height": 1, "weight": 1,
            "dimensionUnit": "CM", "categoryIds": [], "productImageIds": [], "variations": [],
            "productOptionValues": [], "productOptionValueDisplays": [], "relatedProductIds": []}
    body.update(fields)
    r = admin.post("/product/backoffice/products", json=body)
    assert r.status_code == 201, f"create product: {r.status_code}"
    product = r.json()
    product["price"] = body["price"]
    product["sku"] = body["sku"]
    return product


@pytest.fixture
def brand(admin):
    return create_brand(admin)


@pytest.fixture
def product(admin, brand):
    return create_product(admin, price=12.5, brand_id=brand["id"])


def cart(client):
    r = call(client, "GET", "/cart/storefront/cart/items")
    assert r.status_code == 200, f"cart: {r.status_code}"
    return {item["productId"]: item["quantity"] for item in r.json()}


def address(name="Alice Buyer"):
    return {"contactName": name, "phone": "0123456789", "addressLine1": "1 Main Street", "addressLine2": "",
            "city": "Hanoi", "zipCode": "10000", "districtId": 1, "districtName": "District 1",
            "stateOrProvinceId": 1, "stateOrProvinceName": "Province 1", "countryId": 1, "countryName": "Vietnam"}


def order_body(product_id, quantity, price, email, checkout_id=None, coupon=None):
    return {"checkoutId": checkout_id or unique("chk"), "email": email,
            "shippingAddressPostVm": address(), "billingAddressPostVm": address(),
            "note": "test order", "tax": 0, "discount": 0, "numberItem": quantity,
            "totalPrice": price * quantity, "deliveryFee": 0, "couponCode": coupon,
            "deliveryMethod": "YAS_EXPRESS", "paymentMethod": "COD", "paymentStatus": "PENDING",
            "orderItemPostVms": [{"productId": product_id, "productName": "item", "quantity": quantity,
                                  "productPrice": price, "note": "", "discountAmount": 0, "taxAmount": 0,
                                  "taxPercent": 0}]}


DATE_RANGE = {"createdFrom": "2000-01-01T00:00:00Z", "createdTo": "2100-01-01T00:00:00Z"}


def promotion_body(product_ids=None, **fields):
    """A valid, active PRODUCT promotion. The create endpoint reads the active flag from "active"."""
    s = unique("promo")
    body = {"name": f"Promo {s}", "slug": s, "description": "test promotion", "couponCode": s.upper(),
            "applyTo": "PRODUCT", "usageType": "UNLIMITED", "usageLimit": 0,
            "discountType": "PERCENTAGE", "discountPercentage": 10, "discountAmount": 0,
            "minimumOrderPurchaseAmount": 0, "active": True,
            "startDate": "2020-01-01", "endDate": "2099-12-31", "productIds": product_ids or []}
    body.update(fields)
    return body


def create_promotion(admin, product_ids=None, **fields):
    body = promotion_body(product_ids, **fields)
    r = call(admin, "POST", "/promotion/backoffice/promotions", json=body)
    assert r.status_code == 201, f"create promotion: {r.status_code}"
    return r.json()


def put_body(promo, **fields):
    """Full update body built from a promotion detail; the update endpoint reads "isActive"."""
    body = {"id": promo["id"], "name": promo["name"], "slug": promo["slug"], "description": promo["description"],
            "couponCode": promo["couponCode"], "applyTo": promo["applyTo"], "usageType": promo["usageType"],
            "usageLimit": promo["usageLimit"], "discountType": promo["discountType"],
            "discountPercentage": promo["discountPercentage"], "discountAmount": promo["discountAmount"],
            "minimumOrderPurchaseAmount": promo["minimumOrderPurchaseAmount"], "isActive": promo["isActive"],
            "startDate": promo["startDate"][:10], "endDate": promo["endDate"][:10],
            "productIds": [p["id"] for p in promo.get("products") or []]}
    body.update(fields)
    return body


def warehouse_body(**fields):
    s = unique("wh")
    body = {"name": f"Warehouse {s}", "contactName": "Bob Keeper", "phone": "0987654321",
            "addressLine1": "9 Depot Road", "addressLine2": "Unit 2", "city": "Hanoi", "zipCode": "10000",
            "districtId": 1, "stateOrProvinceId": 1, "countryId": 1}
    body.update(fields)
    return body


def create_warehouse(admin, **fields):
    body = warehouse_body(**fields)
    r = call(admin, "POST", "/inventory/backoffice/warehouses", json=body)
    assert r.status_code == 201, f"create warehouse: {r.status_code}"
    return {**body, **r.json()}


class Patient:
    """Wraps a client so that every request is retried while it answers with a server error.

    Use `.raw` for requests whose expected answer is itself a server error.
    """

    def __init__(self, client):
        self.raw = client
        self.profile = getattr(client, "profile", None)

    def request(self, method, path, **kw):
        return call(self.raw, method, path, **kw)

    def get(self, path, **kw):
        return self.request("GET", path, **kw)

    def post(self, path, **kw):
        return self.request("POST", path, **kw)

    def put(self, path, **kw):
        return self.request("PUT", path, **kw)

    def delete(self, path, **kw):
        return self.request("DELETE", path, **kw)

    def ok(self, path, **kw):
        return ok(self.raw, path, **kw)
