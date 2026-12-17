# MS114 notes: ratings, media, search, webhooks, sample data

Files: `test_rating_ratings.py`, `test_media_files.py`, `test_search_catalog.py`, `test_search_sync.py`,
`test_webhook_crud.py`, `test_webhook_delivery.py`, helpers in `async_support.py`.

## (a) Public contract

| Method | Path | Behaviour |
|---|---|---|
| POST | /rating/storefront/ratings | `{content, star, productId, productName}`. Needs a logged-in caller with a COMPLETED order that contains the product; otherwise 403. One rating per user and product. Returns the stored rating. |
| GET | /rating/storefront/ratings/products/{productId} | Public. `pageNo` (0), `pageSize` (5). `{ratingList, totalElements, totalPages}`, newest first. Unrated product gives an empty page with zeros. |
| GET | /rating/storefront/ratings/product/{productId}/average-star | Public. Plain JSON number; `0.0` when there are no ratings. |
| GET | /rating/backoffice/ratings | ADMIN. Filters `productName`, `customerName`, `message` (case-insensitive substring), `createdFrom`/`createdTo`, `pageNo` (0), `pageSize` (5). Same page shape. |
| GET | /rating/backoffice/ratings/latest/{count} | ADMIN. Up to `count` newest ratings; `[]` when count <= 0. |
| DELETE | /rating/backoffice/ratings/{id} | ADMIN. 200 on success; 404 `detail: "RATING {id} is not found"`. |
| POST | /media/medias | ADMIN, multipart: `multipartFile` (JPEG/PNG/GIF content type, and bytes must decode as an image), `caption`, `fileNameOverride` (trimmed). 200 `{id, caption, fileName, mediaType}`. 400 `fieldErrors` contains "File type not allowed..." for other types or non-image bytes. Anonymous 401/403, customer 403. |
| GET | /media/medias/{id} | Public. `{id, caption, fileName, mediaType, url}`; `url` path ends with `/medias/{id}/file/{fileName}`. Unknown id: 404 with an empty body. |
| GET | /media/medias?ids=a,b | Public. Known ids only; 404 when none is known. |
| GET | /media/medias/{id}/file/{fileName} | Public. The stored bytes, with the stored media type and `Content-Disposition: attachment; filename="{fileName as requested}"`. The file name matches case-insensitively. |
| DELETE | /media/medias/{id} | Logged-in caller (see quirks). 204; 404 `detail: "Media {id} is not found"`. |
| GET | /search/storefront/catalog-search | Public. `keyword` (fuzzy by one edit, case-insensitive, over name, brand and category names), `page` (0), `size` (12), `brand`, `category`, `attribute` (comma-separated alternatives, case-insensitive exact values), `minPrice`/`maxPrice` (inclusive), `sortType` DEFAULT, PRICE_ASC or PRICE_DESC. Only published products. Returns `{products[{id,name,slug,thumbnailId,price,isAllowedToOrder,isPublished,isFeatured,isVisibleIndividually,createdOn}], pageNo, pageSize, totalElements, totalPages, isLast, aggregations{brands,categories,attributes}}`. Facets count the keyword matches and ignore the filters. Brand facet keys are lowercase brand-name words. An empty keyword matches nothing. |
| GET | /search/storefront/search_suggest | Public. `keyword` is required (400 without it). Phrase-prefix match on the product name: `{productNames:[{name}]}`. |
| — | (index sync) | Product create, update, publish, unpublish and delete through `/product/backoffice/products` reach search within about 1 s. An unpublished or deleted product disappears from search and suggestions. |
| GET | /webhook/backoffice/events | ADMIN. Seeded events ON_PRODUCT_UPDATED, ON_ORDER_CREATED, ON_ORDER_STATUS_UPDATED `[{id,name}]`, id descending. Anonymous 401, customer 403. |
| GET | /webhook/backoffice/webhooks | ADMIN. `[{id,payloadUrl,contentType,isActive}]`, id descending (newest first). |
| GET | /webhook/backoffice/webhooks/paging | ADMIN. `pageNo` (0), `pageSize` (10). `{webhooks, pageNo, pageSize, totalElements, totalPages, last}`. |
| POST | /webhook/backoffice/webhooks | ADMIN. `{payloadUrl, secret, contentType, isActive, events:[{id}]}`. 201 `{id,payloadUrl,contentType,isActive,secret:null,events:[{id,name:null}]}`. Missing payloadUrl gives 400. Unknown event id gives 404 `EVENT_NOT_FOUND`. |
| GET/PUT/DELETE | /webhook/backoffice/webhooks/{id} | ADMIN. Unknown id gives 404 `detail: "WEBHOOK_NOT_FOUND"`. DELETE returns 204. |
| — | (delivery) | When any product is updated, every webhook registered for ON_PRODUCT_UPDATED receives a POST with `Content-Type: application/json`, usually within about 1 s. The body is the product row after the change, with snake_case column names: `id, name, slug, sku, gtin, price, is_published, is_featured, is_allowed_to_order, is_visible_individually, stock_tracking_enabled, brand_id, parent_id, thumbnail_media_id, dimension_unit, ...`. Backoffice product delete is a soft delete, so it is delivered with `is_published:false`. Creating a product alone is not delivered. Order events fire on order create and order-status change. |
| POST | /sampledata/storefront/sampledata | Body `{}`. Deletes and reloads the product and media sample catalogue. Used to reset the system; never called by these tests, because it would break other tests. |

## (b) Quirks asserted (`@pytest.mark.quirk`)
- Search with an unknown `sortType` returns 500. A negative `page` returns 500.
- An unpublished product still appears in `search_suggest`. This applies only to a product that was created unpublished.
- A product that was deleted or unpublished does not return to catalog-search when it is published again. Only an existing index entry is updated.
- A rating list with `pageSize=0` returns 500. A rating body without `star` returns 500.
- Media download with a file name that does not match, or after the media was deleted, returns 500 ("InputStream must not be null"), not 404.
- Uploading a file name that contains a path (`../escape.png`) returns 500 "Invalid filename", not 400.
- Any logged-in customer may call DELETE `/media/medias/{id}`. A customer gets 404 for an unknown id, not 403.
- `GET /webhook/backoffice/webhooks/{id}` for an existing webhook always returns 500 (lazy-loading error).
- `PUT /webhook/backoffice/webhooks/{id}` returns 500 but still saves `payloadUrl`, `isActive` and `secret`. The events stay unchanged. `contentType` never changes.
- Creating a webhook with an unknown event returns 404, but the webhook row is still stored.
- An inactive webhook (`isActive:false`) is still notified.
- A webhook with a `secret` is never delivered. The `X-Hub-Signature-256` value is built from raw HMAC bytes, not hex, so the HTTP call fails.
- A webhook that has delivered at least once cannot be deleted: DELETE returns 400 because of a foreign key from notifications. Tests retire such webhooks by pointing them at `http://127.0.0.1:1/retired` and deactivating them.

## (c) Not covered, and why
- Successful rating creation, duplicate rating ("Resource already existed"), averages, and backoffice data or deletion of real ratings. A rating requires a COMPLETED order, and no public endpoint sets COMPLETED (payment can only reach PAID). `GET /order/storefront/orders/completed` also returns 500 in this deployment. Only the empty or refused paths are tested.
- Backoffice rating `createdFrom`/`createdTo` filters. Every value tried, including ISO dates, returned 500.
- Webhook signature header. It cannot be checked because delivery with a secret never happens. Payload fields encoded as Debezium decimals (`weight`, `length`, `width`, `height` as `{scale, value}`) and the audit timestamps are not asserted.
- ON_ORDER_CREATED and ON_ORDER_STATUS_UPDATED delivery. Placing orders belongs to another author's area. Here, only "no delivery on product update" is checked for order events.
- The exact number of deliveries per update. Any product update in the system notifies all ON_PRODUCT_UPDATED webhooks, so counts depend on other tests (up to 13 were seen for one path).
- The `attribute` filter on own products. Creating attributes belongs to another author's area.
- `POST /sampledata/storefront/sampledata`. It is destructive (see above).

## (d) Flaky or slow parts
- Search index propagation was about 1 s for create, update, publish and unpublish. `settle()` with a 60 s timeout is used. The "stays hidden" checks wait 3 to 8 s.
- Webhook delivery took about 1 s after a product update. The negative delivery checks sleep 8 to 10 s each, so the delivery file takes about 45 s.
- Each run leaves about 4 retired webhooks (inactive, unreachable URL) that cannot be deleted. Run time for all 6 files is about 75 s.
- Webhook deliveries are shared: any product update by any test notifies every ON_PRODUCT_UPDATED webhook. Tests filter by their own unique sink path.
