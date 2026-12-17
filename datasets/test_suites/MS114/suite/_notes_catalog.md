# Product catalogue tests: notes

Files: `test_catalog_storefront.py`, `test_catalog_brands.py`, `test_catalog_categories.py`. There are 127 test functions and 156 collected cases. 13 tests are marked `quirk`. None are marked `destructive`.

## (a) Public contract relied on

| Method | Path | Behaviour |
|---|---|---|
| GET | /product/storefront/product/{slug} | Detail of a published product: name, brandName, productCategories, productAttributeGroups, price, flags, thumbnailMediaUrl and productImageMediaUrls. Returns 404 for an unknown or unpublished slug. Product variations have their own detail. |
| GET | /product/storefront/products/detail/{id} | Full detail of a published product: sku, gtin, brandId/brandName, categories, attributeValues, variations, thumbnail and productImages. Returns 404 if the product is unknown or unpublished. |
| GET | /product/storefront/products | Paged list of products that are published and visible individually, ordered by id. The default page size is 5. Filters are `productName` (case-insensitive substring), `categorySlug`, and `startPrice`/`endPrice` (inclusive). Fields: productContent, pageNo, pageSize, totalElements, totalPages, isLast. |
| GET | /product/storefront/products/featured | Gives `{productList, totalPage}`. Lists featured products that are published and visible. An out-of-range page returns an empty list. |
| GET | /product/storefront/products/list-featured?productId= | Thumbnails for the given ids. Unknown ids are skipped and published state is not checked. Returns 400 when `productId` is missing. |
| GET | /product/storefront/products/related-products/{id} | Paged related products (default size 5) that are published. Returns 404 for an unknown product. |
| GET | /product/storefront/product-variations/{id} | Published variations of a product that has options. Each variation has `options` = {optionId: value}. Returns `[]` for a product without options and 404 if the product is unknown. |
| GET | /product/storefront/product-option-values/{id} | Option-value rows of a product (productOptionId, productOptionValue, displayType, productOptionName, displayOrder). |
| GET | /product/storefront/product-option-combinations/{id}/values | Distinct (option, value) pairs across the variations. |
| GET | /product/storefront/productions/{id}/slug | For a main product: `{slug, productVariantId: null}`. For a variation: `{parent slug, productVariantId: id}`. Published state is not checked. |
| GET | /product/storefront/products-es/{id} | Search document: id, name, slug, price, flags, thumbnailMediaId, brand, category names and attribute names. Published state is not checked. |
| GET | /product/storefront/brands[?brandName] | All brands. `brandName` is a case-insensitive substring filter. |
| GET | /product/storefront/brands/paging | Gives `{brandContent, pageNo, pageSize(10), totalElements, totalPages, isLast}`. |
| GET | /product/storefront/brand/{slug}/products | Published products of the brand, ordered by creation, including products that are not visible individually. Returns 404 for an unknown slug. |
| GET | /product/storefront/categories[?categoryName] | All categories. `parentId` is -1 for a root category. `categoryImage` is {id, url} or null. |
| GET | /product/storefront/categories/suggestions?limit= | Names of categories that have products, ordered by product count. |
| GET | /product/{storefront,backoffice}/category/{slug}/products | Paged thumbnails (default size 2). Both prefixes return the same result. Returns 404 for an unknown slug. |
| POST | /product/backoffice/brands | Returns 201 with `{id,name,slug,isPublish}` and a Location header ending in `/brands/{id}`. A blank name or slug returns 400. A duplicate name (case-sensitive) returns 400. A name longer than 255 characters returns 400. |
| GET/PUT/DELETE | /product/backoffice/brands/{id} | GET returns 200 or 404. PUT returns 204, 400 (blank or duplicate name) or 404. DELETE returns 204, 404, or 400 if the brand has any product, even an unpublished or deleted one. |
| GET | /product/backoffice/brands/by-ids?ids= | Unknown ids are skipped. Returns 400 without `ids`. |
| POST | /product/backoffice/categories | Returns 201 with the detail (parentId 0 for a root category) and a Location header ending in `/categories/{id}`. A blank name or slug, a duplicate name, or an unknown parent returns 400. A name longer than 255 characters returns 400. |
| GET/PUT/DELETE | /product/backoffice/categories/{id} | PUT replaces every field: omitted optional fields become null and parentId becomes 0. A parent equal to the category itself or to one of its descendants returns 400. DELETE returns 400 while the category has children or products, including deleted products. |
| GET | /product/backoffice/categories/by-ids?ids= | Unknown ids are skipped. |
| * | /product/backoffice/** | An anonymous GET returns 401. An anonymous write is rejected with 401 or 403 (the original returns 403). A customer gets 403. |
| * | /product/storefront/** | Public. |

## (b) Quirks asserted (`@pytest.mark.quirk`)

- **Unpublished brands on the storefront:** storefront brand lists include brands that are not published.
- **Unpublished categories on the storefront:** storefront category lists include categories that are not published.
- **Duplicate brand slug:** a duplicate brand slug is accepted (201).
- **Brand without `isPublish`:** creating a brand without `isPublish` returns 500 (null into a primitive boolean).
- **Brand paging with `pageSize=0`:** returns 500.
- **Product list with `pageSize=0`:** returns 500.
- **Category without `displayOrder`:** creating it returns 500, but the category is saved. Its backoffice detail returns 500 afterwards.
- **Duplicate category slug:** it is accepted, and listing products by that slug then returns 500 ("not unique result").
- **Deleting an unknown category:** returns 400. An unknown brand returns 404.
- **Unpublished products in category listings:** category product lists include unpublished and deleted products.
- **Descriptions swapped on product creation:** the posted `description` is shown as `shortDescription` and the reverse.
- **Product in two categories when paging:** the unfiltered `/storefront/products` query joins categories. With pageSize 1 such a product has totalElements 2 and totalPages 2. With a large page it appears once and totalElements is 1.
- **Hidden related products still counted:** unpublished related products are filtered out after paging, so totalElements still counts them.

## (c) Not covered on purpose

- **Storefront product-attribute and attribute-group paging:** these belong to the attribute author's area.
- **`GET /product/products`:** it needs a login (401 when anonymous), so it is a checkout and internal endpoint.
- **Backoffice product listing, export, latest, by-brands, by-categories and for-warehouse:** they belong to the backoffice product author.
- **Category `imageId` pointing to a missing media id:** creation succeeds, but then the **full unfiltered category list returns 500 for everyone**. This breaks shared state, so there is no test. One such record was created during probing and has since been deleted, and the list is fine again. Other authors must not do this.
- **Error message texts and 500 responses for malformed ids or numbers** (for example `/brands/abc`): these are framework artifacts.

## (d) Flaky or slow

- Nothing is asynchronous in this area, so `settle()` is not needed.
- All 156 cases take about 12–13 s.
- The suite passed 3 times in a row and once with REVERSE=1.
- Each run adds about 150 brands, categories and products. The `displayOrder` quirk test adds one category with a null displayOrder per run, which only breaks that category's own backoffice detail.
