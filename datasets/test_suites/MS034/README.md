# MS034 functional test suite (microservices-sample)

- System ID: MS034
- Repository: https://github.com/vmudigal/microservices-sample
- Commit: 68d004f
- Services in scope: api-gateway, service-one, service-two, with Consul (one node), RabbitMQ, MongoDB and MySQL. ELK, Weave Scope and the Angular web application are not run.

## Public contract

GET on `/`, `/service-one/`, `/service-two/`, `/actuator/health`, `/actuator/info`, `/service-one/actuator/health`, `/service-two/actuator/health`, through the gateway only.

## Start the system

```bash
ROOT="/d/Final Year Project/decompositor/datasets"
SRC="$ROOT/microservices/local/MS034/src"   # checkout of 68d004f
MSYS_NO_PATHCONV=1 docker run --rm -v "$(cygpath -m "$SRC"):/src" -v ms035_m2:/root/.m2 -w /src \
  maven:3.8.6-eclipse-temurin-8 mvn -B -DskipTests package
export MS034_SRC="$(cygpath -m "$SRC")"
cd "$ROOT/test_suites/MS034"
docker compose -f docker-compose.ms034.yml up -d
```

The compose file raises the gateway timeout from 1 s: slow 404 responses from service two otherwise turned into 504 at random.

## Run the tests

```bash
"$PY" -m pip install -r requirements.txt
"$PY" -m pytest -v
```

`BASE_URL` (default `http://127.0.0.1:26080`), `READY_TIMEOUT` (600 s), `REVERSE_ORDER=1`. A run takes about three minutes because two tests wait for the scheduled update.

## State and reset

Values are random and change over time, so tests check shape, agreement between the services and change, never fixed values. Reset with `docker compose ... down`, then `up -d`.

## Quirk tests

1. Each service answers 404 in a different error format.
2. A route with no service behind it (`/service-three/`) gives 500.
3. Service two's own value is set once at startup and never changes, because scheduling is not enabled.

## Pinned source

The source is registered as a submodule: `git submodule update --init datasets/microservices/MS034`. The start steps above work from that revision; build from a disposable copy under the ignored `datasets/microservices/local/MS034/src`.
