# MS004 functional test suite (ftgo-application)

- System ID: MS004
- Repository: https://github.com/microservices-patterns/ftgo-application
- Commit: 558dfc53b11d30a5f1d995c0c6d58d5106c28189
- Services in scope: consumer, restaurant, order, kitchen, accounting, delivery, order-history, api-gateway.
- Infrastructure run: MySQL 8 (eventuate image), Kafka, ZooKeeper, Eventuate CDC, DynamoDB Local and its table initialiser.

## Public contract

| Service | Method and path | Behaviour | Gateway |
| --- | --- | --- | --- |
| consumer | POST /consumers | create, returns `consumerId` | yes |
| consumer | GET /consumers/{id} | name (and `consumerId` 0) | no |
| restaurant | POST /restaurants | create with address and menu, returns `id` | no |
| restaurant | GET /restaurants/{id} | id and name | no |
| order | POST /orders | create; starts the create-order saga | yes |
| order | GET /orders/{id} | orderId, state, orderTotal | no |
| order | POST /orders/{id}/cancel, /revise | start the saga; return the order as it was before | yes |
| order | GET /restaurants/{id} | replicated restaurant | no |
| gateway | GET /orders/{id} | `{"orderInfo": {orderId, state}}` | own handler |
| order-history | GET /orders?consumerId= | history, newest first | yes |
| order-history | GET /orders/{id} | one order | no |
| kitchen | POST /tickets/{id}/accept | `{"readyBy": ...}`; ticket id equals order id | no |
| kitchen | GET /restaurants/{id} | replicated restaurant | no |
| accounting | GET /accounts/{id} | echoes the id | no |
| delivery | POST /couriers/{id}/availability | `{"available": bool}` | no |
| delivery | GET /deliveries/{id} | state, courier, actions; delivery id equals order id | no |

Order states seen: APPROVAL_PENDING, APPROVED, REJECTED, CANCEL_PENDING, CANCELLED, REVISION_PENDING.

## Start the system

Run from Git Bash with Docker running. The project needs JDK 8, so it is built in a container. The first Gradle build took about 30 minutes; the image build a few more.

```bash
ROOT="/d/Final Year Project/decompositor/datasets"
SRC="$ROOT/microservices/local/MS004/src"
git clone -c core.autocrlf=false <repository or local copy> "$SRC"   # CRLF breaks gradlew and the shell scripts
git -C "$SRC" checkout 558dfc53b11d30a5f1d995c0c6d58d5106c28189
git -C "$SRC" apply "$ROOT/test_suites/MS004/build-fixes.patch"

export MS004_SRC="$(cygpath -m "$SRC")"
MSYS_NO_PATHCONV=1 docker run --rm --memory 3g -v "$MS004_SRC:/src" -v ms004_gradle:/root/.gradle -w /src \
  eclipse-temurin:8-jdk ./gradlew --no-daemon -Dorg.gradle.jvmargs=-Xmx1g \
  :ftgo-consumer-service:assemble :ftgo-restaurant-service:assemble :ftgo-order-service:assemble \
  :ftgo-kitchen-service:assemble :ftgo-accounting-service:assemble :ftgo-delivery-service:assemble \
  :ftgo-order-history-service:assemble :ftgo-api-gateway:assemble

cd "$ROOT/test_suites/MS004"
C="docker compose -f docker-compose.ms004.yml"
$C build
# Start in stages: infrastructure, then CDC once MySQL has created its schemas, then the services.
$C up -d zookeeper kafka mysql dynamodblocal dynamodblocal-init && sleep 60
$C up -d cdc-service && sleep 30
$C up -d
```

Stop with `$C down -v`. The running stack uses about 3.5 GB of memory.

Host ports, bound to 127.0.0.1: gateway 21000, consumer 21001, restaurant 21002, order 21003, kitchen 21004, accounting 21005, delivery 21006, order-history 21007.

Deviations from the repository:

- `build-fixes.patch`: the DynamoDB initialiser ran `pip install awscli --upgrade` on Python 2.7, which now fails building PyYAML. Versions are pinned. No application source is changed, and no repository URL (jcenter still answered).
- Standalone compose file: fixed image versions from `gradle.properties`, remapped ports, infrastructure ports not published (so the Kafka external listener is removed), 256 MB JVM heaps, `restart: on-failure`.
- Zipkin and the Kafka GUI are not run; services log that spans are dropped. The GraphQL gateway and the AWS Lambda restaurant variant are not part of the original compose file and are not run.

## Run the tests

```bash
python -m venv "$ROOT/microservices/local/MS004/venv"
PY="$ROOT/microservices/local/MS004/venv/Scripts/python"
"$PY" -m pip install -r requirements.txt
"$PY" -m pytest -v
```

| Variable | Default | Meaning |
| --- | --- | --- |
| `BASE_URL` | unset | if set, the default for every URL below (a monolith) |
| `GATEWAY_BASE_URL` | `http://127.0.0.1:21000` | gateway paths |
| `CONSUMER_BASE_URL` | `...:21001` | /consumers |
| `RESTAURANT_BASE_URL` | `...:21002` | /restaurants |
| `ORDER_BASE_URL` | `...:21003` | order service view of /orders/{id} and /restaurants/{id} |
| `KITCHEN_BASE_URL` | `...:21004` | /tickets, kitchen view of /restaurants/{id} |
| `ACCOUNTING_BASE_URL` | `...:21005` | /accounts |
| `DELIVERY_BASE_URL` | `...:21006` | /couriers, /deliveries |
| `ORDER_HISTORY_BASE_URL` | `...:21007` | history view of /orders/{id} |
| `READY_TIMEOUT` | `600` | seconds to wait for the system |
| `ASYNC_TIMEOUT` | `60` | seconds to wait for each asynchronous effect |
| `SETTLE_SECONDS` | `8` | how long a state must stay unchanged in "nothing happens" tests |

Before testing, the suite waits until a full order has been approved and has reached delivery and history. Run serially.

### Targeting a monolith

Three paths are served by more than one original service with different bodies: `GET /orders/{id}` (gateway, order, history) and `GET /restaurants/{id}` (restaurant, order, kitchen). With only `BASE_URL`, a monolith is expected to answer as the gateway and the restaurant service do. Tests that need another view carry the `split_view` marker: exclude them with `-m "not split_view"`, or give the monolith separate prefixes and point the override variables at them.

## State and reset

There are no delete endpoints. Every test creates its own consumers and uses unique names, so the suite can be rerun on dirty data. It does rely on no message consumer being stuck (see suspected bugs 1 and 2) and makes a courier available itself before accepting tickets. Couriers accumulate across runs.

Reset everything with `$C down -v` followed by the staged start above.

## Quirk tests

Tests marked `quirk` assert behaviour that looks like a bug or a framework artifact. To score without them use `-m "not quirk"`. Status 400/415 for unreadable input comes from Spring and is asserted without the marker.

## Suspected bugs

1. **One bad revision stalls all order processing.** A revision that omits one of the order's line items returns 200, leaves the order in REVISION_PENDING, and every order created afterwards stays APPROVAL_PENDING. Reproduced once on the running system after the baseline runs; not in the suite because it breaks the shared stack. An unknown item name takes a similar path (from source, not tried).
2. **Accepting a ticket with no courier available stalls delivery.** The accept returns 200; afterwards new orders get no delivery (404), even once a courier is available again. Reproduced the same way; not in the suite.
3. `Ticket.accept` never sets the state to ACCEPTED (the assignment is inside a comment), so a ticket can be accepted repeatedly (asserted).
4. There are no preparing, ready or picked-up endpoints, although the domain has those transitions.
5. Negative and zero quantities, empty orders and past delivery times are accepted (asserted).
6. Unknown restaurant, unknown menu item, missing `lineItems`, unknown or cancelled ticket and past `readyBy` return 500 (asserted).
7. `GET /accounts/{id}` returns 200 for any string and never looks up an account (asserted).
8. `GET /consumers/{id}` reports `consumerId` 0 (asserted).
9. The gateway's ticket, delivery and bill lookups are unimplemented, so its order details hold only id and state (asserted as the response shape).
10. The order minimum is `Integer.MAX_VALUE`, so no revision is ever refused for it; consumer validation only checks that the consumer exists (from source).
11. Order history ignores revisions.

## Not covered

- Endpoints: all the application endpoints in the contract table are exercised. Not exercised: actuator, Swagger UI and API docs (infrastructure); the order service's gRPC server (not REST, port not published); gateway `PUT /orders/**` and `PUT /consumers` routes (no service implements PUT); POST pass-through on the gateway for unknown `/orders/**` paths.
- Order history `startKey` pagination: the endpoint accepts no page parameter, so only the null value is seen.
- Ticket states after accept, pickup and drop-off: no endpoint reaches them.
- Saga compensation after a payment failure: the accounting service authorizes every request and no endpoint disables an account.
- The transient states APPROVAL_PENDING, CANCEL_PENDING and REVISION_PENDING: they cannot be observed reliably.
- HEAD, OPTIONS, concurrency, load, service failure, error response bodies.
