# MS007 functional test suite (CoolStore)

- System ID: MS007
- Repository: https://github.com/jbossdemocentral/coolstore-microservice
- Commit: 8f56c52ede2fa235792f3f7fdc921f46fe068ec7
- Services in scope: coolstore-gw, catalog, inventory, cart, rating, review. The pricing module (a rules library), SSO and the web UI are not run.

## Public contract

All paths are served by the gateway under `/api`.

| Method | Path | Behaviour |
| --- | --- | --- |
| GET | /api/products | catalogue with availability and rating |
| GET | /api/cart/{cartId} | cart, created empty if new |
| POST, DELETE | /api/cart/{cartId}/{itemId}/{quantity} | add, remove |
| POST | /api/cart/{cartId}/{tmpId} | replace the cart with a temporary cart |
| POST | /api/cart/checkout/{cartId} | empty the cart |
| POST | /api/rating/{itemId}/{rating} | add a rating, 201 |
| GET | /api/review/{itemId} | reviews, may be empty |

Carts: item 329299 has a 25% promotion; shipping is charged by the discounted item total and is free from 75.

## Start the system

Run from Git Bash with Docker running. No source file is changed.

```bash
ROOT="/d/Final Year Project/decompositor/datasets"
SRC="$ROOT/microservices/local/MS007/src"
git clone <repository or local copy> "$SRC"
git -C "$SRC" checkout 8f56c52ede2fa235792f3f7fdc921f46fe068ec7

cat > "$SRC/../settings.xml" <<'XML'
<settings><mirrors><mirror><id>rh-https</id><mirrorOf>jboss-maven-repository,redhat-*,jboss-*</mirrorOf>
<url>https://maven.repository.redhat.com/ga/</url></mirror></mirrors></settings>
XML
for s in cart-service catalog-service coolstore-gw rating-service; do
  MSYS_NO_PATHCONV=1 docker run --rm -v "$(cygpath -m "$SRC"):/src" -v ms007_m2:/root/.m2 -w /src/$s \
    maven:3.8.6-eclipse-temurin-8 mvn -B -q -DskipTests package
done
for s in inventory-service review-service; do
  MSYS_NO_PATHCONV=1 docker run --rm -v "$(cygpath -m "$SRC/.."):/w" -v ms007_m2:/root/.m2 -w /w/src/$s \
    maven:3.5.4-jdk-8 mvn -B -q -s /w/settings.xml -DskipTests package
done

export MS007_SRC="$(cygpath -m "$SRC")"
cd "$ROOT/test_suites/MS007"
docker compose -f docker-compose.ms007.yml up -d
```

The gateway listens on 127.0.0.1:22080.

Deviations from the OpenShift deployment: a compose stack; inventory runs on WildFly 10.1 with an in-memory H2 datasource instead of EAP with PostgreSQL; SSO and data grid are off.

## Run the tests

```bash
"$PY" -m pip install -r requirements.txt
"$PY" -m pytest -v
```

| Variable | Default | Meaning |
| --- | --- | --- |
| `BASE_URL` | `http://127.0.0.1:22080` | application root |
| `READY_TIMEOUT` | `600` | seconds to wait for the system |
| `REVERSE_ORDER` | unset | `1` runs the tests in reverse order |

## State and reset

Tests use unique cart and item ids, so reruns need no reset. Ratings are stored in MongoDB, carts in memory. Reset with `docker compose -f docker-compose.ms007.yml down -v`, then `up -d`.

## Limits

- Ratings shown in the catalogue are not compared with stored ratings. A product without a rating counts as a failed call in the gateway's circuit breaker, which then shows the fallback rating for every product for a while, so the value is not deterministic.
- Gateway fallbacks for unavailable services are not exercised.

## Quirk tests

1. Ratings are not range checked.
2. A non-numeric rating or quantity returns an empty object with status 200.
3. Zero and negative quantities are accepted; a zero-quantity line is charged shipping.
4. The response to an add shows the list price on the line, while totals use the discounted price.

## Pinned source

The source is registered as a submodule: `git submodule update --init datasets/microservices/MS007`. The start steps above work from that revision; build from a disposable copy under the ignored `datasets/microservices/local/MS007/src`.
