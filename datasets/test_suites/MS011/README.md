# MS011 black-box functional suite: monolith-vs-microservices

- System ID: MS011
- Repository: https://github.com/annaojdowska/monolith-vs-microservices.git
- Commit: 78df47d5de2c31cb84be862390911680391fea5e
- Business services: city-service, route-service
- Infrastructure: config server (required); Eureka registry and Zuul gateway
  (only needed to serve both services from a single base URL)

## Public contract under test

| Endpoint | Behaviour asserted |
|---|---|
| `GET /city/info?name=` | Case-insensitive lookup of Gdynia, Gdansk, Sopot; JSON `name`, `state`, `population`. No match: 200 with empty body. No `name`: 400. Write methods: 405. |
| `GET /route/route` | JSON array of 10000 names, a permutation of `Loc0`..`Loc9999`, order differs between calls. Parameters ignored. Write methods: 405. |

## Start the system

Needs Docker Desktop, git, Python 3.11. Git Bash, with `$SUITE` set to this
directory and `$WORK` to an empty working directory (here
`datasets/microservices/local/MS011`, git-ignored).

```bash
git clone <repo url or local copy> "$WORK/repo"
cd "$WORK/repo"
git checkout 78df47d5de2c31cb84be862390911680391fea5e
git apply "$SUITE/startup/build-fixes.patch"

# build (the project targets Java 8)
MSYS_NO_PATHCONV=1 docker run --rm -v "$(pwd -W):/src" -v ms011_m2:/root/.m2 -w /src \
  maven:3.8-eclipse-temurin-8 mvn -B -q -DskipTests clean package

export MS011_REPO="$(pwd -W)"
cd "$SUITE/startup"
docker compose -p ms011 --profile gateway up -d   # omit --profile gateway for direct access only
```

Startup takes about 30 s direct and up to about 90 s through the gateway
(Eureka registration). Ready when both of these return 200:

    curl "http://127.0.0.1:19000/city/info?name=sopot"
    curl http://127.0.0.1:19000/route/route

| Host port | Target |
|---|---|
| 19000 | gateway (both services) |
| 19100 | city-service |
| 19101 | route-service |

## Why the build fixes are needed

The commit does not build or start as published:

1. The five module POMs name parent POMs (`com.microservices:*`) that are not in
   the repository. They are pointed at the root POM.
2. `RouteApplication.java` has a line break inside the identifier
   `RouteApplication`, which does not compile.
3. Spring Boot 2.3.0 is incompatible with Spring Cloud Greenwich.SR3 (both
   services fail with `NoClassDefFoundError:
   .../HandlerMethodArgumentResolversHolder`). Boot is set to 2.1.8, the line
   Greenwich SR3 was released against.

The compose file also sets `CONFIG_SERVICE_PASSWORD`, and puts all containers in
one network namespace because `localhost` is hardcoded for the config server and
Eureka. MongoDB, RabbitMQ and Zipkin are declared as dependencies but no
endpoint uses them, so they are not started. Connection warnings in the logs are
expected.

## Run the tests

```bash
python -m venv "$WORK/venv"
"$WORK/venv/Scripts/python" -m pip install -r "$SUITE/requirements.txt"
cd "$SUITE"
BASE_URL=http://127.0.0.1:19000 "$WORK/venv/Scripts/python" -m pytest -v
```

| Variable | Meaning |
|---|---|
| `BASE_URL` | One origin serving `/city/...` and `/route/...` (gateway or monolith) |
| `CITY_BASE_URL` | Optional override for city endpoints |
| `ROUTE_BASE_URL` | Optional override for route endpoints |

Without the gateway:

```bash
CITY_BASE_URL=http://127.0.0.1:19100 ROUTE_BASE_URL=http://127.0.0.1:19101 \
  "$WORK/venv/Scripts/python" -m pytest -v
```

## Reset and stop

The suite only reads, and the services keep no mutable state (city data is
in memory and fixed; routes are generated per request), so it can be rerun as
is. To reset anyway, or to stop:

```bash
cd "$SUITE/startup"
docker compose -p ms011 --profile gateway down
```

`docker volume rm ms011_m2` removes the Maven cache.

## Not covered

- Actuator, Hystrix stream and other framework management endpoints, and the
  config server and Eureka APIs: infrastructure, not business behaviour.
- Route ordering quality (nearest neighbour): coordinates are never returned.
- Trailing-slash and suffix variants of paths: framework routing defaults.
- Error response bodies: framework-specific.
- Service-to-service calls: there are none in the source. The cross-service
  tests check that the two services coexist without affecting each other.

## Suspected bugs (asserted as current behaviour)

- An unknown city returns 200 with an empty body instead of 404.
- `GET /route/route` takes no input and always does an O(n^2) computation over
  10000 random points, returning a different result on each call. This looks
  like a deliberate benchmark load more than a bug, but it is unbounded CPU work
  per request.
