# Product backoffice suite notes

Files: `test_productadmin_products.py`, `test_productadmin_variations.py`, `test_productadmin_attributes.py`.
All `/product/backoffice/**` calls need an ADMIN bearer token: no token gives 401 on GET and 401 or 403 on writes, a customer token gives 403, and an invalid token gives 401.

## (a) Public contract relied on

| Method | Path | Behaviour |
|---|---|---|
| POST | /product/backoffice/products | 201 `{id,name,slug}`; slug stored lower-case. 400 for blank name/slug, price < 0, length < width, name > 255 chars, duplicate slug (case-insensitive), sku or gtin among published products, or an unknown category. 404 for an unknown brand. Missing price, length or variations is rejected (>= 400). An empty gtin may be shared. |
| GET | /product/backoffice/products/{id} | Full detail (`isVisible`, `brandId`, `categories`, `parentId`, ...); also returns unpublished products. 404 if unknown. |
| PUT | /product/backoffice/products/{id} | 204; replaces fields, brand, categories, related products and option values; updates existing variations (by id) and adds new ones. 400 for validation or uniqueness errors (state unchanged); 404 if unknown. |
| DELETE | /product/backoffice/products/{id} | 204; soft delete (isPublished=false, still readable in backoffice, 404 on storefront). Repeating it returns 204; unknown id returns 404. Slug, SKU and GTIN become reusable. |
| GET | /product/backoffice/products?pageNo&pageSize&product-name&brand-name | Page (default size 5) of published, individually visible products ordered by id. Name filter is a case-insensitive substring match (trimmed); brand filter is an exact, case-sensitive match. Bad paging is rejected. |
| GET | /product/backoffice/export/products | Same filter as the list, as full export rows (brandId, brandName, ...). |
| GET | /product/backoffice/products/by-ids?ids= | Rows for existing ids (published or not, variations included); unknown ids are ignored. Without `ids`: 400. |
| GET | /product/backoffice/products/by-brands?ids= | All products of the brands, ordered by id. |
| GET | /product/backoffice/products/latest/{n} | n <= 0 returns []; otherwise up to n products, newest first. |
| GET | /product/backoffice/products/related-products/{id} | Related products (incl. unpublished); 404 if unknown. Storefront related listing omits unpublished ones. |
| GET | /product/backoffice/products/for-warehouse?name&sku&selection[&productIds] | Case-insensitive match on name OR sku; ALL / YES (in ids) / NO (not in ids). name and sku are required (400). |
| PUT | /product/backoffice/products/update-quantity | 204 (unknown ids ignored). |
| GET | /product/backoffice/category/{slug}/products | Page of the category's products (default size 2). |
| GET | /product/backoffice/product-variations/{id} | Published child variations with options map `{optionId: value}`; [] if the product has no options; 404 if unknown. |
| CRUD | /product/backoffice/product-options[/{id}], /paging | 201/200/204; blank → 400; duplicate name → 400; unknown get/put → 404; delete in use → 400. Paging default size 10. |
| GET | /product/backoffice/product-option-values | All product option values with productId, productOption, value. |
| CRUD | /product/backoffice/product-attribute-groups[/{id}], /paging | Same pattern; deleting a group that still has attributes → 400. |
| CRUD | /product/backoffice/product-attribute[/{id}], /paging | Response `{id,name,productAttributeGroup(name or null)}`; unknown group → 400; unknown id → 404 (also delete); delete while used by values → 400. |
| POST/PUT/DELETE | /product/backoffice/product-attribute-value[/{id}] | Create 201 `{id,nameProductAttribute,value}`; unknown product/attribute or missing attribute → 400; update/delete unknown → 404. GET `/{productId}` lists a product's values. |
| GET/POST/PUT | /product/backoffice/product-template[/{id}], /paging | Template with `productAttributeTemplates[{productAttribute{id,name},displayOrder}]`; PUT replaces name and attribute list. Blank or duplicate name, or unknown attribute → 400; unknown → 404. |
| GET | /product/storefront/product/{slug} | Published products only (404 otherwise), including variations and products not visible individually. Shows brandName, category names, hasOptions, and attribute values grouped by group name ("None group" for ungrouped attributes). |
| GET | /product/storefront/products?productName | Only published and individually visible products. |
| GET | /product/storefront/products/featured | Featured, published, visible products. |
| GET | /product/storefront/product-variations/{id}, product-option-values/{id}, product-option-combinations/{id}/values, productions/{id}/slug | Reflect the variations and options created in the backoffice. |

## (b) Quirks asserted (`@pytest.mark.quirk`)

- Create stores `description` as shortDescription and `shortDescription` as description; metaDescription takes the `description` input. Update maps them correctly.
- PUT on a product fails (400) unless `productOptionValues` names at least one existing product option, even for products without options.
- PUT with the same category ids as already linked removes all categories.
- The backoffice product list and export leave out products without a brand (inner join on brand).
- DELETE of a missing product option or attribute group returns 204.
- GET product-attribute-value/{unknown productId} returns 400, not 404.
- Variations are silently ignored when `productOptionValues` is empty.
- Unpublishing (deleting) a parent product leaves its variations published and reachable on the storefront.

## (c) Not covered, and why

- `PUT /backoffice/products/subtract-quantity` (and storefront restore): called by other services. Stock quantity is not exposed by any product endpoint, so the effect cannot be observed. update-quantity is only checked for its 204 response.
- `GET /backoffice/products/by-categories`: it filters on product-category link ids instead of category ids, so results depend on id coincidences and are not deterministic.
- Thumbnail and product images (`thumbnailMediaId`, `productImageIds`): need media uploads, and the responses contain architecture-specific absolute media URLs.
- `/storefront/products-es/{id}` and `/product/products` (checkout list): internal service-to-service reads, covered by others or not meaningful to an admin.
- Brands and categories CRUD: other author; only used as fixtures here.
- Template DELETE: not supported (returns 500 "method not supported"); not asserted.
- Null SKU: SKU uniqueness also applies to null, so only one published product may lack an SKU. This is not tested because a published null-SKU product would break other suites. All products here have unique SKUs.
- `for-warehouse` without `selection` or with an invalid value, and products with several displays per option, return 500 (server errors). These are not asserted.

## (d) Flaky or slow

- Nothing flaky in 3 forward runs and 1 REVERSE=1 run (148 items, about 15 s).
- `featured?pageSize=100000` and `latest/100000` read whole tables. They grow slowly as runs add products but stay fast.
- Every product write is synchronous; no `settle()` was needed.
