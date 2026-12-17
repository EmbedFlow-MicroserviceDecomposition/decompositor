# Customer, location and tax suite notes

Files: `test_customer_profile.py`, `test_customer_addresses.py`, `test_location_countries.py`,
`test_location_states.py`, `test_location_addresses.py`, `test_tax_classes.py`, `test_tax_rates.py` (89 tests, 14 quirk, 0 destructive).

## (a) Public contract relied on

| Method | Path | Behaviour |
|---|---|---|
| GET | /customer/storefront/customer/profile | CUSTOMER login: 200 `{id, username, email, firstName, lastName}` of caller; anonymous 401 |
| POST | /customer/storefront/customer/guest-user | CUSTOMER login: 200 `{userId, email "*_guest@yas.com", password "GUEST"}`; guest can log in, profile email is lower-cased, firstName GUEST |
| GET | /customer/storefront/user-address | caller's addresses with district/state/country names and `isActive`; default first; others' addresses never shown |
| POST | /customer/storefront/user-address | 200 `{id, userId, addressGetVm{...}, isActive}`; first address isActive=true, later false |
| PUT | /customer/storefront/user-address/{addressId} | 200; makes that address the only default (only caller's addresses affected) |
| DELETE | /customer/storefront/user-address/{addressId} | 200; 404 if not the caller's / already deleted |
| GET | /customer/storefront/user-address/default-address | 200 address detail; 404 when no default |
| GET | /customer/backoffice/customers?pageNo= | ADMIN: `{totalUser, customers[<=10], totalPage}`; beyond-last page `{0, [], 0}` |
| POST | /customer/backoffice/customers | ADMIN: 201 echo of username/email/names; login works with given password; duplicate username/email or blank/invalid field 400 |
| GET | /customer/backoffice/customers/{email} | ADMIN: 200 CustomerAdminVm (case-insensitive); unknown 404; malformed email 400 |
| GET/PUT/DELETE | /customer/backoffice/customers/profile/{id} | ADMIN: get 200; put 204 updates first/last name and email (visible in storefront profile); delete 204 disables login (token 400) |
| GET | /location/storefront/countries, /location/backoffice/countries | all countries sorted by name; seeded VN "Viet Nam"/VNM, US "United States", CA "Canada"/CAN |
| GET | /location/backoffice/countries/{id} | 200 / 404 |
| GET | /location/backoffice/countries/paging | `{countryContent, pageNo, pageSize, totalElements, totalPages, isLast}`, defaults 0/10 |
| POST/PUT/DELETE | /location/backoffice/countries[/{id}] | 201 echo / 204 / 204; duplicate code2 or name (case-insensitive) 400; size/blank validation 400; unknown 404; country with states delete 400 |
| GET | /location/storefront/state-or-provinces/{countryId} | states of country sorted by name; unknown country `[]`; VN has 63 seeded |
| GET | /location/backoffice/state-or-provinces?countryId= | same list as storefront |
| GET | /location/backoffice/state-or-provinces/paging?countryId= | most recently modified first; page fields as above |
| GET/POST/PUT/DELETE | /location/backoffice/state-or-provinces[/{id}] | 200/201/204/204; duplicate name in same country (case-insensitive) 400, same name in other country OK; unknown country 404; unknown id 404 |
| GET | /location/backoffice/state-or-provinces/state-country-names?stateOrProvinceIds= | `[{stateOrProvinceId, stateOrProvinceName, countryName}]` for known ids; missing param 400 |
| GET | /location/storefront/district/{stateId}, /location/backoffice/district/{stateId} | `[{id, name}]`; Hà Nội includes Ba Đình, Hoàn Kiếm, ...; Cà Mau includes Năm Căn ...; backoffice needs ADMIN |
| POST/GET/PUT/DELETE | /location/storefront/addresses[/{id}] | create 200 (needs bearer token), get 200 with names (public), put 204 full replace, delete 200; unknown 404; country unknown 404; size/null validation 400 |
| GET | /location/storefront/addresses?ids= | known ids only; missing param 400 |
| GET/POST/PUT/DELETE | /tax/backoffice/tax-classes[/{id}] | list sorted by name; 201/204/204; duplicate name 400; blank/too long/missing id 400; unknown 404; class with rates delete 400 |
| GET | /tax/backoffice/tax-classes/paging, /tax/backoffice/tax-rates/paging | page fields; rate rows `{id, rate, zipCode, taxClassName, stateOrProvinceName, countryName}` |
| GET/POST/PUT/DELETE | /tax/backoffice/tax-rates[/{id}] | 201 echo / 204 / 204; unknown class 404; null rate/country/class or zip > 25 chars 400 |
| GET | /tax/backoffice/tax-rates/tax-percent | rate number for class+country+state+zip; rate with null/empty zip matches any zip; no match 0.0; missing taxClassId/countryId 400; seeded VAT/Hồ Chí Minh/70000 = 8.0 |
| GET | /tax/backoffice/tax-rates/location-based-batch | matching TaxRateVm list for the given class ids; missing taxClassIds 400 |
| all | /*/backoffice/** | anonymous 401, CUSTOMER 403 |

## (b) Quirks asserted
- Country code2 shorter than 3 chars is returned right-padded with a space ("VN ").
- State lists/paging without `countryId` are empty.
- Location address with unknown state or district id: 400 (database constraint), not 404.
- Create customer response has `id: null`.
- Deleted (disabled) customer profile is still readable by id.
- Unknown customer id on backoffice profile GET/PUT/DELETE: 500.
- Find customer by email only matches users whose username is that email (normal customers: 404).
- Customer list `totalUser` = rows on this page, `totalPage` = 1.
- Guest-user creation needs a CUSTOMER login (anonymous 403) and returns 200, not 201.
- User address endpoints reject anonymous callers with 403, not 401.
- Choosing an unknown address id as default returns 200 and clears the default.
- Invalid user-address payload (bad country, phone too long): 500.
- Tax class name uniqueness is case-sensitive (unlike countries/states).
- Tax rate without stateOrProvinceId is rejected with 400 although the field is optional.

## (c) Not covered, deliberately
- Creating customers with role other than CUSTOMER (ADMIN would create extra admins; unknown role gives 500 after partially creating the user).
- Backoffice customer list membership/order: Keycloak order by username with many leftover users; only shape asserted.
- Paging with pageSize=0 or negative pageNo (500, framework artifact).
- Non-numeric path ids (500, framework artifact).
- Tax percent with several matching rates (row picked is undefined).
- Tax rate paging omitting rates whose state id does not exist (position in pages depends on global data).
- Anonymous read of any location address by id (public in source; privacy-relevant but asserted only implicitly via the address GET tests).
- Location header values on 201 responses (contain internal paths).

## (d) Flaky or slow
- No flakiness seen in 3 normal runs and 1 REVERSE=1 run (about 15 s each).
- `test_seeded_vat_rate_for_ho_chi_minh` assumes nobody else adds a VAT rate for Hồ Chí Minh with zip 70000 or a null/empty zip.
- Random 3-char country codes are retried on clash; the 2-char padding test retries up to 20 codes.
