# MS030 functional test suite (sample-spring-microservices)

- System ID: MS030
- Repository: https://github.com/piomin/sample-spring-microservices
- Commit: b3f6ea40869cff403039e70b25f049193b8946a0
- Services in scope: account-service, customer-service. Discovery and gateway are run as infrastructure. Zipkin is not run.

## Public contract

The paths are those of the original gateway. A monolith tested with a single `BASE_URL` must serve:

| Method | Path | Behaviour |
| --- | --- | --- |
| GET | /api/accounts | all accounts |
| GET | /api/accounts/{id} | one account, 404 if missing |
| GET | /api/accounts/number/{number} | first account with that number, 404 if none |
| GET | /api/accounts/customer/{customerId} | list, may be empty |
| POST | /api/accounts | create; empty 200 if the body has an id |
| DELETE | /api/accounts/{id} | `true` or `false` |
| GET | /api/customers | all customers |
| GET | /api/customers/{id} | customer with its accounts, 404 if missing |
| GET | /api/customers/pesel/{pesel} | first customer with that pesel, 404 if none |
| POST | /api/customers | create; empty 200 if the body has an id |
| DELETE | /api/customers/{id} | `true` or `false` |

## Start the system

Run from Git Bash. It needs Docker and about 1.5 GB of free memory. The build uses a JDK 8 image because the project is Spring Boot 1.4.

```bash
ROOT="/d/Final Year Project/decompositor/datasets"
SRC="$ROOT/microservices/local/MS030/src"
git clone <repository or local copy> "$SRC"
git -C "$SRC" checkout b3f6ea40869cff403039e70b25f049193b8946a0

export MS030_SRC="$(cygpath -m "$SRC")"
MSYS_NO_PATHCONV=1 docker run --rm -v "$MS030_SRC:/src" -v ms030_m2:/root/.m2 -w /src \
  maven:3.9.9-eclipse-temurin-8 mvn -B -q -DskipTests package

cd "$ROOT/test_suites/MS030"
docker compose -f docker-compose.ms030.yml up -d
```

Ports (bound to 127.0.0.1): gateway 18765, account-service 18222, customer-service 18333, discovery 18761. Startup takes about 1-2 minutes. The suite waits for it (`READY_TIMEOUT`, default 180 s).

Deviations from the repository's own `docker-compose.yml`: standalone compose file, `eclipse-temurin:8-jre` with the built jars mounted (instead of building `openjdk:8-jdk-alpine` images), host ports remapped, `EUREKA_INSTANCE_PREFERIPADDRESS=true`, heap limited to 256 MB, Zipkin omitted. No source file is changed.

## Run the tests

```bash
python -m venv "$ROOT/microservices/local/MS030/venv"
PY="$ROOT/microservices/local/MS030/venv/Scripts/python"
"$PY" -m pip install -r requirements.txt
"$PY" -m pytest -v
```

| Variable | Default | Meaning |
| --- | --- | --- |
| `BASE_URL` | `http://localhost:18765` | application root; paths above are appended |
| `ACCOUNT_BASE_URL` | `$BASE_URL/api/accounts` | replaces the whole account prefix, e.g. `http://localhost:18222` |
| `CUSTOMER_BASE_URL` | `$BASE_URL/api/customers` | replaces the whole customer prefix, e.g. `http://localhost:18333` |
| `READY_TIMEOUT` | `180` | seconds to wait for the system |

Run serially (no pytest-xdist): some tests briefly store a record that breaks queries for everyone.

## State and reset

All data is in memory. Reset by restarting:

```bash
docker compose -f docker-compose.ms030.yml restart account-service customer-service
```

Tests delete what they create and tolerate extra records. They need the seed data (accounts 1-7, customers 1-4) to be present and unmodified, and no record with a null number, pesel or customerId. Restart if a run is killed midway, or if someone has deleted seed data.

Stop with `docker compose -f docker-compose.ms030.yml down`.

## Quirk tests

Tests marked `quirk` assert behaviour that looks like a bug or a framework artifact. They are part of the default run. A monolith must reproduce them to pass; to score without them use `-m "not quirk"`.

## Suspected bugs

1. Id is `list size + 1`, so after deleting an older record two live records can share an id (asserted).
2. POST has no validation. An account without `customerId` makes every per-customer account query, `GET /customers/{id}` and `DELETE /customers/{id}` return 500 (asserted).
3. A null `number` or `pesel` makes unknown-value lookups return 500 instead of 404 (asserted).
4. `GET /customers/{id}` writes the accounts into the stored customer, so the list and pesel lookup return a stale snapshot (asserted).
5. Text after a dot in number or pesel is dropped, so `/number/111111.x` finds `111111` (asserted).
6. A numeric `type` is accepted as the enum position (asserted).
7. POST with an id returns 200 with an empty body instead of an error (asserted).
8. Duplicate numbers and pesels are accepted (asserted).
9. Deleting a customer leaves its accounts, and a later customer can reuse the id and inherit them (first part asserted).
10. The ArrayList stores are not thread-safe (from source, not tested).
11. Gateway only: PATCH on `/api/...` is answered 200 with the GET response, while the services answer 405. Not asserted, since it comes from the gateway.

## Not covered

- Actuator and management endpoints on the services and gateway (`/health`, `/info`, `/shutdown`, `/restart`, and so on), the Eureka UI, and Zipkin: infrastructure.
- HEAD and OPTIONS.
- Behaviour when the account service is unavailable, concurrency, and load.
- Error response bodies (framework-specific).
