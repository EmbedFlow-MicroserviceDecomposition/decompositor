# MS118 functional test suite (LakesideMutual)

- System ID: MS118
- Repository: https://github.com/Microservice-API-Patterns/LakesideMutual
- Commit: 357ca2db7e6b814fce663183f2be954b051e6be4
- Images: built from source at the pinned commit, native arm64 (no published images).
- Services in scope: customer-core, customer-management-backend, customer-self-service-backend, policy-management-backend (Java, Spring Boot 3.3, H2, embedded ActiveMQ in policy-management).
- Not run: the three frontends, spring-boot-admin, and risk-management-server. **risk-management-server is Node.js** (gRPC on 50051, consumes the `newpolicies` queue) although the metric-analysis manifest counts it as a Java service; it has no HTTP API.

## Public contract

The frontends call three backends; customer-core is only called by those backends (with API keys) and is tested through them. Paths collide between backends (`/customers`, `/insurance-quote-requests`), so the single `BASE_URL` puts each backend under a prefix. A monolith must serve the same prefixes.

| Prefix | Backend |
| --- | --- |
| `/customer-self-service` | customer self-service (login token in `X-Auth-Token`) |
| `/customer-management` | customer management (staff, no auth) |
| `/policy-management` | policy management (staff, no auth) |

| Method | Path | Behaviour |
| --- | --- | --- |
| POST | /customer-self-service/auth | `{email, password}` → `{email, token}`; 401 if wrong |
| POST | /customer-self-service/auth/signup | `{email, password}` → `{email}` |
| GET | /customer-self-service/user | `{email, customerId?}` of the token's user |
| POST | /customer-self-service/customers | Register the user's customer profile (needs token) |
| GET | /customer-self-service/customers/{id} | Customer profile with `moveHistory` |
| PUT | /customer-self-service/customers/{id}/address | Change address; old address goes to `moveHistory` |
| GET | /customer-self-service/customers/{id}/insurance-quote-requests | The customer's quote requests |
| GET | /customer-self-service/cities/{postalCode} | `{cities: [...]}` (public) |
| POST | /customer-self-service/insurance-quote-requests | Request a quote (own customer only) |
| GET, PATCH | /customer-self-service/insurance-quote-requests/{id} | Read; accept or reject a received quote (`{status}`) |
| GET | /customer-management/customers?filter&limit&offset | Paged directory `{filter, limit, offset, size, customers}` ordered by first then last name; filter is a case-sensitive substring of either name |
| GET, PUT | /customer-management/customers/{id} | Read; update profile |
| GET, PATCH | /customer-management/interaction-logs/{customerId} | Interaction log; acknowledge |
| GET | /customer-management/notifications | Notifications list |
| GET | /policy-management/customers[/{id}] | Same directory as customer management |
| GET | /policy-management/customers/{id}/policies?expand | The customer's policies |
| GET, POST | /policy-management/policies?limit&offset&expand | Paged policies (newest first); create |
| GET, PUT, DELETE | /policy-management/policies/{id}?expand | Read, update, delete; `expand=customer` embeds the customer |
| GET, PATCH | /policy-management/insurance-quote-requests[/{id}] | Staff view; respond with `QUOTE_RECEIVED` (+ expiry, premium, limit) or `REQUEST_REJECTED` |
| POST | /policy-management/riskfactor/compute | `{birthday, postalCode}` → `{riskFactor}` |

Quote request states: `REQUEST_SUBMITTED` → `QUOTE_RECEIVED` or `REQUEST_REJECTED`; `QUOTE_RECEIVED` → `QUOTE_ACCEPTED`, `QUOTE_REJECTED` or `QUOTE_EXPIRED`; `QUOTE_ACCEPTED` → `POLICY_CREATED`. Accepting creates a policy whose type, start date and deductible come from the request and whose end date, premium and limit come from the quote.

Risk factor = (age group + locality) / 2, integer division. Age group: ≤25 → 40, 26-40 → 20, 41-50 → 50, 51-60 → 60, 61-70 → 70, 71-90 → 90, >90 → 100. Locality: postal codes 1000-1999 and 8000-8999 → 80, 5000-5999 → 10, other numbers → 30, non-numeric → 0.

Not compared: HAL `_links` (they contain internal host names), `_expandable`, error bodies (they include stack traces), generated ids and timestamps. Dates are compared by calendar day and amounts numerically, because the backends format them differently.

## Start the system

```bash
export MS118_SRC=~/Desktop/FYP/decompositor/datasets/microservices/local/MS118/src   # clone at 357ca2d
cd ~/Desktop/FYP/private-suites/MS118/startup
docker compose build && docker compose up -d
```

The proxy is published on `127.0.0.1:20118`; the system answers within about 30 seconds.

Deviations from the repository's `docker-compose.yml`:

- `Dockerfile.java` replaces each service's Dockerfile with the same build steps on `eclipse-temurin:21` (`openjdk:21-slim-buster` no longer exists). No source file is changed.
- No frontends, spring-boot-admin or risk-management-server.
- `RATE_LIMIT_PERMINUTE=1000000` for customer self-service. Its rate limit counts requests per client IP, and every request arrives from the proxy, so the default 60 per minute would throttle the suite. The scoring environment for a monolith must not rate-limit the suite either.
- A test-only nginx (`nginx.conf`) provides the prefixes above.

## Run the tests

```bash
cd ~/Desktop/FYP/private-suites/MS118/suite && ../../.venv/bin/python -m pytest -v
```

| Variable | Default | Meaning |
| --- | --- | --- |
| `BASE_URL` | `http://127.0.0.1:20118` | application root |
| `READY_TIMEOUT` | `600` | seconds to wait for the system |
| `SETTLE_TIMEOUT` | `20` | seconds for a change to reach the other side of the quote workflow |
| `EXPIRY_TIMEOUT` | `150` | seconds for an expired quote to be marked as expired |
| `QUIET_PERIOD` | `3` | seconds to wait before checking that something did not change |
| `REVERSE` | unset | `1` runs the tests in reverse order |
| `RUN_DESTRUCTIVE` | unset | `1` also runs the destructive test |

Run serially. For an implementer, use `../run_suite.sh MS118 <BASE_URL>`.

## State and reset

Every test signs up its own users and registers its own customers, so tests run on a dirty system and in any order. They need the seed data: 50 customers with logins (for example `admin@example.com` / `1password` → customer `rgpp0wkpec`) and policy `fvo5pkqerr`. Reset with `docker compose down -v && docker compose up -d` (H2 databases are recreated and reseeded).

## Eventual consistency

Quote requests, quotes, decisions, expiry and policy creation travel between self-service and policy management over JMS queues. Tests poll both sides for up to `SETTLE_TIMEOUT` seconds. Expiry is a job that runs every 60 seconds in the original; `test_quote_expires` sets an expiry 5 seconds ahead and polls up to `EXPIRY_TIMEOUT`.

## Destructive test

`test_policy_without_type_breaks_policy_lists` creates a policy without a type, after which the customer's policy list and the full policy list return 500 until a reset. It is skipped by default. Reset, run it with `RUN_DESTRUCTIVE=1 ... -m destructive`, then reset again.

## Quirk tests

Tests marked `quirk` assert behaviour that looks like a bug or a framework artifact. A monolith must reproduce them to pass; to score without them use `-m "not quirk"`.

## Suspected bugs and oddities

1. Request validation is mostly inactive in the backends: sign-up accepts any email text, registration accepts a future birthday, an empty address change clears the address, negative amounts are accepted (asserted, quirk).
2. Customer-core validates; its rejections reach clients as 502 (incomplete registration, invalid phone) (asserted, quirk).
3. Invalid quote transitions, quotes without amounts, invalid currencies, missing policy periods or premiums, incomplete quote requests and negative page sizes return 500 (asserted, quirk).
4. Unknown status values in quote responses and decisions return 200 and change nothing (asserted, quirk).
5. Duplicate or incomplete sign-up returns 401 (asserted, quirk).
6. Any logged-in user can read any customer profile (asserted, quirk); quote requests are protected (401 for others).
7. Registering a second customer re-links the login to the new customer (asserted, quirk).
8. The customer's view of an accepted request never shows the policy id; the staff view does (asserted, quirk). The self-service handler for the policy-created event ignores the id and logs "has expired".
9. **Race after acceptance.** Self-service sends the customer's decision before committing its own status change. Policy management often answers first; the self-service handler then tries `QUOTE_RECEIVED → POLICY_CREATED`, throws, and the event is lost. In 30 trials, 4 customer views stayed at `QUOTE_ACCEPTED` for good, although the policy was created and staff saw `POLICY_CREATED`. Tests therefore accept either `POLICY_CREATED` or `QUOTE_ACCEPTED` as the customer's final state after acceptance, and assert the staff view and the policy exactly.
10. Deleting a policy twice returns 204 both times (asserted, quirk).
11. A policy without a type breaks policy lists (asserted, destructive).
12. Staff quote responses accept a past expiry date; the request then expires at the next expiry run (not asserted beyond the expiry test).

## Not covered

- The customer-management chat over STOMP WebSocket (`/ws`), and therefore interaction logs with content and notifications with entries.
- risk-management-server (Node.js, gRPC) and the `newpolicies` queue.
- Rate limiting (disabled by configuration, see above), actuator endpoints, Swagger UI.
- Load, concurrency and broker outages.

## Baseline

`baseline-report.txt`: 127 tests plus 1 destructive test, all passing in 10 runs: after reset, three times on a dirty system, twice in reverse order, after a second reset, through `run_suite.sh`, the destructive test alone after a reset, and again after a reset. Two earlier attempts (kept privately in `../reports/`) failed 1-2 acceptance tests in some runs; that led to finding the race in suspected bug 9.
