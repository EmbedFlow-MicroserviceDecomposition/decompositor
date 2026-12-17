# Purchase flow notes (cart, order, payment, promotion, inventory)

Files: `test_cart_items.py`, `test_order_placement.py`, `test_order_queries.py`, `test_payment_providers.py`,
`test_promotion_codes.py`, `test_inventory_warehouses.py`. The helper module is `purchase_support.py`.
Fixture products get a fresh brand because checkout-related product lookups fail for products without a brand.

## (a) Public contract

Auth rules: unauthenticated GET on `/backoffice/**` returns 401. Unauthenticated writes return 401 or 403.
A CUSTOMER calling `/backoffice/**` gets 403. Anonymous callers of the cart get 403.

| Method | Path | Behaviour |
|---|---|---|
| GET | /cart/storefront/cart/items | 200, list of the caller's own lines `{productId, quantity}`. A new user gets `[]`. Anonymous gets 403. |
| POST | /cart/storefront/cart/items | `{productId, quantity>=1}` returns 200 with the line. Adding an existing product sums the quantities. An unknown product returns 404. A missing or invalid field returns 400. |
| PUT | /cart/storefront/cart/items/{productId} | `{quantity>=1}` sets the absolute quantity and creates the line if absent, returning 200. An unknown product returns 404. A quantity below 1 returns 400. |
| DELETE | /cart/storefront/cart/items/{productId} | 204, even when the line is absent. Only the caller's line is affected. |
| POST | /cart/storefront/cart/items/remove | A list of `{productId, quantity}`. Each line is decreased, or deleted when the quantity is at least what is present. The response lists the lines that remain after adjustment, or `[]`. Conflicting duplicates return 400. A quantity below 1 returns 400. |
| POST | /order/storefront/checkouts | Empty or missing items return 400. Anonymous gets 403. A valid body returns 500 (quirk). |
| GET/PUT | /order/storefront/checkouts/{id}, /checkouts/status, /checkouts/{id}/payment-method, /orders/checkout/{id} | An unknown id returns 500 (quirk). |
| POST | /order/storefront/orders | A missing email, checkoutId, address, deliveryMethod, paymentMethod, paymentStatus, totalPrice or item list returns 400. An unknown enum returns 400. A valid body returns 500 and stores nothing (quirk). |
| GET | /order/storefront/orders/my-orders?productName=&orderStatus= | 200 with the caller's orders. `productName` is required (400). An unknown status returns 400. |
| GET | /order/storefront/orders/completed?productId= | For an admin: 200 `{"isPresent": false}` without orders. Missing `productId` returns 400. |
| PUT | /order/storefront/orders/status | An unknown order returns 500 (quirk). |
| GET | /order/backoffice/orders | Needs a full ISO date-time `createdFrom` and `createdTo`. With filters (email, productName, orderStatus, billingCountry, billingPhoneNumber) and no match: `{"orderList": null, "totalElements": 0, "totalPages": 0}`. An unknown status, or a date without a time, returns 400. |
| GET | /order/backoffice/orders/latest/{count} | 200 with a list of at most `count` items. A count of 0 or less returns `[]`. A non-numeric count returns 400. |
| GET | /order/backoffice/orders/{id} | An unknown id returns 500 (quirk). |
| POST | /order/backoffice/orders/csv | With full filters: 200, an attachment, and the header line `Id,Order status,Payment status,Email,Phone,Order total,Shipping status,Created on`. |
| GET | /payment/storefront/payment-providers | 200 for anyone. Returns the enabled providers, including `COD` ("Cash on Delivery", "cod-config") and `PAYPAL` ("paypal", "paypal-config"). Pageable with `page` and `size`. |
| POST | /payment/backoffice/payment-providers | 201 echoing id, name and configureUrl. A missing id, name or configureUrl returns 400. A duplicate id returns 400. |
| PUT | /payment/backoffice/payment-providers | 200 and updates name, configureUrl and enabled. `enabled` controls whether the provider appears on the storefront. An unknown id returns 404. |
| POST | /payment/init, /payment/capture | Login required (401). COD, or any method other than PAYPAL, returns 500 (quirk). |
| GET | /payment/cancel | Login required. 200 with the text `Payment cancelled`. |
| POST | /promotion/backoffice/promotions | 201 with the terms echoed, `usageCount` 0, and an active flag read from `active`. Validation returns 400 for: percentage over 100; LIMITED with a limit of 0; a zero discount; an empty target list; end before start; a blank slug or code; a missing date. A code or slug matching an active promotion returns 400. The code of an inactive promotion may be reused. |
| GET | /promotion/backoffice/promotions/{id} | 200 with details including `products` or `brands` (name and price). Unknown returns 404. |
| GET | /promotion/backoffice/promotions | Pageable. Filters by `promotionName` and `couponCode` (substring, case-insensitive). |
| PUT | /promotion/backoffice/promotions | Full update with the flag read from `isActive`. Unknown returns 404. Deactivating makes the code unknown to verify. |
| DELETE | /promotion/backoffice/promotions/{id} | 200 when unused, after which the promotion returns 404. A used promotion returns 400 and is kept. |
| POST | /promotion/{backoffice,storefront}/promotions/verify | Valid: `{isValid: true, productId: <cheapest eligible product>, couponCode, discountType, discountValue}`. Below the minimum, or `orderPrice <= 0`, returns 400. No eligible product returns 404. An unknown or inactive code returns 404. An exhausted LIMITED promotion returns 400. |
| POST | /promotion/{backoffice,storefront}/promotions/updateUsage | Each line increments `usageCount` by one. An unknown code returns 404. |
| GET/POST | /inventory/backoffice/warehouses | Create returns 201 `{id, name}`. Validation errors return 400. A duplicate name returns 400. The list holds `{id, name}`. |
| GET/PUT/DELETE | /inventory/backoffice/warehouses/{id} | The detail includes the address fields. PUT returns 204 and DELETE returns 204, after which the warehouse returns 404 and its name is free again. Unknown ids return 404. |
| GET | /inventory/backoffice/warehouses/paging | `{warehouseContent, pageNo, pageSize, totalElements, totalPages, isLast}`. |
| GET | /inventory/backoffice/stocks?warehouseId= | A new warehouse returns `[]`. A missing `warehouseId` returns 400. |
| GET | /inventory/backoffice/warehouses/{id}/products | `existStatus=YES` for an empty warehouse returns `[]`. Missing filters return 400. |
| PUT | /inventory/backoffice/stocks | An unknown stock id is ignored (200). |

## (b) Quirks asserted

- Anonymous cart calls return 403, not 401.
- Unauthenticated POST/PUT/DELETE return 403, because of CSRF, in services that do not disable it (cart, order, promotion and inventory). Payment returns 401. Tests accept either 401 or 403.
- Adding an unpublished product to the cart succeeds.
- The cart quantity is a 32-bit integer and wraps: 2147483647 + 1 gives -2147483648.
- `remove` with identical duplicate lines applies each line, so 3 - 1 - 1 = 1.
- Checkout creation returns 500 for both customers and admin, even with a valid branded product. The cart is unchanged.
- Order placement returns 500 for both customers and admin. Nothing is stored: there are no my-orders, no backoffice list entry, no cart change and no product change.
- Unknown checkout and order ids return 500, not 404. The order service has no shared error handler, so most order errors are plain 500s.
- An order address with a blank field is not validated (500 rather than 400).
- `my-orders` for an anonymous caller returns 500.
- `orders/completed` for a customer returns 500. It forwards the customer token to the admin-only product-variations route.
- Backoffice order list without both dates returns 500. CSV export without filter fields returns 500.
- `/payment/init` and `/payment/capture` for COD return 500 ("No payment handler"). Only PayPal has a handler.
- Promotion create ignores `isActive` and reads `active`. Update reads `isActive`.
- Promotion create without `applyTo` returns 500.
- Promotion verify ignores start and end dates, so an expired promotion verifies as valid.
- Storefront promotion verify returns 500 for a customer, because the customer token is forwarded to admin-only product routes. Anonymous callers get 403.
- `updateUsage` keeps incrementing past `usageLimit`.
- Adding a product to a warehouse (`POST /stocks`) returns 500 for every product, so no stock can ever exist. An unknown product or warehouse also returns 500.
- Stock history returns 500. The warehouse product search with `existStatus` NO or ALL returns 500.

## (c) Not covered and why

- Successful checkout, order, payment capture and order status transitions (PAID, ACCEPTED), and the my-orders/backoffice/CSV content of real orders. These are impossible at this revision because creation always fails.
- The effect of orders on stock (`subtract-quantity`), cart emptying after an order, and promotion usage driven by an order, for the same reason. Static review also suggests the order service never sends the subtract, cart-delete and promotion-usage calls, because `retrieve()` has no terminal call.
- Tax in checkout: the order service does not call tax at all at this revision.
- Stock quantity adjustment, stock history content and product stock sync are impossible because stocks cannot be created.
- PayPal init and capture: excluded by instruction, since they need the external PayPal sandbox.
- Promotions applied to CATEGORY: they work like BRAND but were not exercised.

## (d) Flaky or slow

- The original system can briefly refuse operations that depend on other services, answering with 500.
  - The cause appears to be a downstream circuit breaker. Its configured instance name does not match the one the code uses, so the defaults apply, and the breaker stays open for up to about 60 s.
  - It trips after the bursts of failing calls that the quirk tests trigger. This was seen for warehouse create and detail (location) and for the admin `orders/completed` check (product).
  - Calls whose expected answer is not a server error therefore go through `purchase_support.call` / `Patient`, which retries on 5xx for up to 120 s. Quirk calls that expect a 500 use `admin.raw`.
  - A forward run takes about 50 s. A reversed run takes about 4 min because inventory tests wait for the breaker to recover.
- Some failure-path tests use `quietly()` (3 s) to confirm that nothing changed afterwards.
- Every run permanently adds brands, products, promotions, warehouses and disabled payment providers. Enabled payment providers are disabled again in `finally`.
