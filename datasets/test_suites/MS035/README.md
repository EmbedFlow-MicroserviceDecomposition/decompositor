# MS035 functional test suite (micro-company)

- System ID: MS035
- Repository: https://github.com/idugalic/micro-company (commit 9102aa0)
- Configuration: https://github.com/idugalic/micro-company-config, branch axon3-boot (commit 1456d35), copied to `config/`
- Services in scope: api-gateway, authserver, command-side-blog, command-side-project, query-side-blog, query-side-project, with RabbitMQ. Eureka, config server, admin server and circuit-breaker dashboard are not run.
- The repository's own `monolithic/` module is not used and must not be shown to an implementer.

## Public contract

| Server | Method | Path |
| --- | --- | --- |
| gateway | POST | /command/blog/blogpostcommands, .../{id}/publishcommand |
| gateway | POST | /command/project/projectcommands, .../{id}/updatecommand |
| gateway | GET | /query/blog/blogposts, /{id}, /search, /search/{name} |
| gateway | GET | /query/project/projects, /{id} |
| token | POST | /uaa/oauth/token |
| token | GET | /uaa/oauth/token_key, /uaa/oauth/check_token |

## Start the system

The source targets Java 11 but its Spring Boot version needs JAXB, so it is built and run on Java 8.

```bash
ROOT="/d/Final Year Project/decompositor/datasets"
SRC="$ROOT/microservices/local/MS035/src"   # checkout of 9102aa0
MSYS_NO_PATHCONV=1 docker run --rm -v "$(cygpath -m "$SRC"):/src" -v ms035_m2:/root/.m2 -w /src \
  maven:3.8.6-eclipse-temurin-8 mvn -B -DskipTests -Djava.version=1.8 clean package \
  -pl api-gateway,authserver,command-side-blog-service,command-side-project-service,query-side-blog-service,query-side-project-service -am
export MS035_SRC="$(cygpath -m "$SRC")"
cd "$ROOT/test_suites/MS035"
docker compose -f docker-compose.ms035.yml up -d
```

Gateway on 127.0.0.1:25000, token server on 127.0.0.1:25999.

## Run the tests

```bash
"$PY" -m pip install -r requirements.txt
"$PY" -m pytest -v
```

| Variable | Default | Meaning |
| --- | --- | --- |
| `BASE_URL` | unset | one address serving both gateway and /uaa paths (a monolith) |
| `AUTH_BASE_URL` | `$BASE_URL` or `http://127.0.0.1:25999` | token server, without /uaa |
| `READY_TIMEOUT` | `600` | seconds to wait for the system |
| `REVERSE_ORDER` | unset | `1` runs the tests in reverse order |

## State and reset

Read models are in memory. Tests use unique titles, names and years, so reruns need no reset. Reset with `docker compose ... down`, then `up -d`.

## Limits

- Error text of constraint violations is checked by substring; its order is not stable.
- The WebSocket event feed on the gateway is not tested.
- HAL profile and schema documents are not tested.

## Quirk tests

1. A project update returns 202 but the read side never changes.
2. The gateway rejects every bearer token, including valid ones, because its key settings are under `spring.oauth2`; all gateway calls are therefore anonymous.

## Pinned source

The source is registered as a submodule: `git submodule update --init datasets/microservices/MS035`. The start steps above work from that revision; build from a disposable copy under the ignored `datasets/microservices/local/MS035/src`.

The configuration is also registered at `third_party/micro-company-config`. The source submodule contains the upstream `monolithic/` module: remove it from any copy given to an implementer.
