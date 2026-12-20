# MS033 functional test suite (java-microservice, todo reminders)

- System ID: MS033
- Repository: https://github.com/harish71/java-microservice
- Commit: 2880ffb60cf0cd0afd8455cbeb1789a51ffbb62f
- Services in scope: api-gateway, oauth-server, user-service, remainder-service. Kafka and ZooKeeper run as infrastructure. Eureka, config server, admin, JMX monitoring and the nginx proxy are not run. mail-service is not run: it has no public route.

## Public contract

| Server | Method | Path |
| --- | --- | --- |
| token | POST | /oauth/token (password and refresh grants, client todo-app) |
| gateway | GET | /accounts, /accounts/me, /accounts/me/todos, /todos |
| gateway | POST | /accounts/me/todos |

All gateway paths need a bearer token.

## Start the system

```bash
ROOT="/d/Final Year Project/decompositor/datasets"
SRC="$ROOT/microservices/local/MS033/src"
git clone <repository or local copy> "$SRC" && git -C "$SRC" checkout 2880ffb60cf0cd0afd8455cbeb1789a51ffbb62f
for s in api-gateway user-service oauth-server; do
  MSYS_NO_PATHCONV=1 docker run --rm -v "$(cygpath -m "$SRC"):/src" -v ms033_m2:/root/.m2 -w /src/$s \
    maven:3.8.6-eclipse-temurin-8 mvn -B -q -DskipTests package
done
MSYS_NO_PATHCONV=1 docker run --rm -v "$(cygpath -m "$SRC"):/src" -v ms033_m2:/root/.m2 -w /src \
  maven:3.8.6-eclipse-temurin-8 mvn -B -q -DskipTests package -pl remainder-service -am
export MS033_SRC="$(cygpath -m "$SRC")"
cd "$ROOT/test_suites/MS033"
docker compose -f docker-compose.ms033.yml up -d
```

Gateway on 127.0.0.1:23018, token server on 127.0.0.1:23017.

## Run the tests

```bash
"$PY" -m pip install -r requirements.txt
"$PY" -m pytest -v
```

| Variable | Default | Meaning |
| --- | --- | --- |
| `BASE_URL` | unset | one address serving both gateway and token paths (a monolith) |
| `OAUTH_BASE_URL` | `$BASE_URL` or `http://127.0.0.1:23017` | token server |
| `READY_TIMEOUT` | `600` | seconds to wait for the system |
| `REVERSE_ORDER` | unset | `1` runs the tests in reverse order |

## State and reset

Data is in memory; accounts cannot be created through the public API. Tests use unique captions, so reruns need no reset. Reset with `docker compose ... down`, then `up -d`.

## Limits

- The number of seeded todos and their ids are not asserted (the seed loader can run more than once).
- Outbound mail events are not observable and not tested.

## Quirk tests

1. An unknown user gets 401 with an internal message.
2. The owner of a new todo comes from the request body, not the token.
3. A create with an existing id overwrites that todo, including another user's.
4. `/todos` returns todo ids in the shape of users.
5. Invalid todos give 500, not 400, and a successful create gives 200 with an empty body.

## Pinned source

The source is registered as a submodule: `git submodule update --init datasets/microservices/MS033`. The start steps above work from that revision; build from a disposable copy under the ignored `datasets/microservices/local/MS033/src`.
