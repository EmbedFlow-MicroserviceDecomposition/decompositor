# MS031 functional test suite (sample-spring-microservices-new)

- System ID: MS031
- Repository: https://github.com/piomin/sample-spring-microservices-new
- Commit: 905529a715c30827e49bd6d58cfcf579b22bad2e
- Services in scope: employee-service, department-service, organization-service. Config, discovery and gateway run as infrastructure. Zipkin is not run. The services keep data in memory and use no database.

## Public contract

A monolith tested with a single `BASE_URL` must serve these paths, including the trailing slash on collections.

| Method | Path | Behaviour |
| --- | --- | --- |
| GET, POST | /employee/ | list; create |
| GET | /employee/{id} | one employee |
| GET | /employee/department/{departmentId} | list, may be empty |
| GET | /employee/organization/{organizationId} | list, may be empty |
| GET, POST | /department/ | list; create |
| GET | /department/{id} | one department |
| GET | /department/organization/{organizationId} | list, may be empty |
| GET | /department/organization/{organizationId}/with-employees | calls employees |
| GET, POST | /organization/ | list; create |
| GET | /organization/{id} | one organization |
| GET | /organization/{id}/with-departments | calls departments |
| GET | /organization/{id}/with-employees | calls employees |
| GET | /organization/{id}/with-departments-and-employees | calls departments, which call employees |

## Start the system

Run from Git Bash with Docker running. The project targets Java 25 and Spring Boot 4.1, so it is built in a JDK 25 image. No source file is changed.

```bash
ROOT="/d/Final Year Project/decompositor/datasets"
SRC="$ROOT/microservices/local/MS031/src"
git clone <repository or local copy> "$SRC"
git -C "$SRC" checkout 905529a715c30827e49bd6d58cfcf579b22bad2e

export MS031_SRC="$(cygpath -m "$SRC")"
MSYS_NO_PATHCONV=1 docker run --rm -v "$MS031_SRC:/src" -v ms031_m2:/root/.m2 -w /src \
  maven:3.9.11-eclipse-temurin-25 mvn -B -q -DskipTests -Dcyclonedx.skip=true package

cd "$ROOT/test_suites/MS031"
docker compose -f docker-compose.ms031.yml up -d
```

Ports, bound to 127.0.0.1: gateway 20060, employee 20081, department 20082, organization 20083. Startup and service discovery take a few minutes; the suite waits (`READY_TIMEOUT`).

Deviations from the repository's `docker-compose.yml`:

- Standalone compose file running the built jars on `eclipse-temurin:25-jre`, with remapped ports, a 192-256 MB heap limit and no Zipkin.
- **Gateway routes are supplied through `SPRING_APPLICATION_JSON`.** At this commit the config server defines them under `spring.cloud.gateway.routes`, which the Spring Cloud version in use ignores, so every gateway path returns 404. The compose file repeats the same three routes under `spring.cloud.gateway.server.webflux.routes`.

## Run the tests

```bash
python -m venv "$ROOT/microservices/local/MS031/venv"
PY="$ROOT/microservices/local/MS031/venv/Scripts/python"
"$PY" -m pip install -r requirements.txt
"$PY" -m pytest -v
```

| Variable | Default | Meaning |
| --- | --- | --- |
| `BASE_URL` | `http://127.0.0.1:20060` | application root |
| `EMPLOYEE_BASE_URL` | `$BASE_URL/employee` | replaces the whole employee prefix, e.g. `http://127.0.0.1:20081` |
| `DEPARTMENT_BASE_URL` | `$BASE_URL/department` | same, e.g. `http://127.0.0.1:20082` |
| `ORGANIZATION_BASE_URL` | `$BASE_URL/organization` | same, e.g. `http://127.0.0.1:20083` |
| `READY_TIMEOUT` | `300` | seconds to wait for the system |
| `RUN_DESTRUCTIVE` | unset | `1` also runs the destructive tests |

Run serially (no pytest-xdist).

## State and reset

All data is in memory and there is no delete or update endpoint. Tests use unique values and large random foreign keys, so they can be rerun without a reset. They need the seed data, and no employee with a null `departmentId` or `organizationId` and no department with a null `organizationId`.

Reset by recreating the whole stack (with `MS031_SRC` set):

```bash
docker compose -f docker-compose.ms031.yml down
docker compose -f docker-compose.ms031.yml up -d
```

Do not use `docker compose restart` for only the three services: in testing, stale service discovery entries then made gateway and cross-service calls fail with 404 for several minutes.

Stop with `docker compose -f docker-compose.ms031.yml down`.

## Destructive tests

The three tests in `test_zz_destructive.py` create records that break queries until the services restart. They are skipped by default. Reset, run them, then reset again:

```bash
RUN_DESTRUCTIVE=1 "$PY" -m pytest -v -m destructive
```

## Quirk tests

Tests marked `quirk` assert behaviour that looks like a bug or a framework artifact. A monolith must reproduce them to pass; to score without them use `-m "not quirk"`.

## Suspected bugs

1. Gateway routes are ignored (see deviations). Not asserted.
2. An unknown id returns 500 instead of 404, on all resources and organization views (asserted).
3. Department and organization reads return the stored objects, which the `with-*` calls overwrite. Results of plain GETs therefore depend on earlier requests and go stale (asserted).
4. `with-departments` shows employees only if `/department/organization/{id}/with-employees` was called earlier (asserted).
5. One POST with a missing `departmentId` or `organizationId` makes the matching filter queries return 500 for everyone, permanently (asserted, destructive).
6. POST accepts empty departments and organizations, negative ages, and references to records that do not exist (asserted).
7. A department's employees are matched by `departmentId` only, whatever their `organizationId` (asserted).
8. Clients can post nested `employees` or `departments`, which are stored and served (asserted).
9. Ids are `list size + 1` on a list that is not thread-safe (from source, not tested).

## Not covered

- Actuator, Swagger UI, `/v3/api-docs`, the Eureka UI, the config server and the gateway's `/{service-id}/**` discovery paths: infrastructure.
- HEAD, OPTIONS, and collection paths without the trailing slash.
- Behaviour when a downstream service is unavailable, concurrency and load.
- Error response bodies.
