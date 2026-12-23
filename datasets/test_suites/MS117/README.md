# MS117 functional test suite (quarkus-super-heroes)

- System ID: MS117
- Repository: https://github.com/quarkusio/quarkus-super-heroes
- Commit: ae00455c01a7a50d89ae8f1db99483abd27abe25 (2026-11-23), Quarkus 3.40.1, Java 25
- Images: built from source at the pinned commit (the published `java25-latest` tags move), native arm64.
- Services in scope: rest-heroes (Hibernate Reactive, Postgres), rest-villains (Hibernate ORM, Postgres), rest-fights (MongoDB, Kafka producer, REST and gRPC clients), rest-narration (LangChain4j/OpenAI), grpc-locations (**Kotlin**, gRPC, MariaDB), event-statistics (Kafka consumer, WebSockets). Infrastructure: Kafka, Apicurio schema registry.
- Not run: ui-super-heroes (browser UI, not a service in the manifest), observability stack.

## Public contract

The services have no gateway; their paths do not overlap, so an nginx edge gives one `BASE_URL` (`startup/nginx.conf`). Locations are gRPC only and are reached through the fights API.

| Method | Path | Behaviour |
| --- | --- | --- |
| GET | /api/heroes, /api/villains `?name_filter` | Whole roster (order not specified); filter is a case-insensitive substring, empty filter = all |
| POST | /api/heroes, /api/villains | `{name 3-50, level >= 0, otherName, picture, powers}` → 201, empty body, `Location` ending in `/api/<kind>/<id>`. **Villains: stored level = round(level × 0.5)** |
| GET, PUT, PATCH, DELETE | /api/heroes/{id}, /api/villains/{id} | Read (404 if absent); full replace (204; absent fields cleared; 404); partial update (200 with the result; null fields ignored; 404); delete (204, also when absent) |
| PUT, DELETE | /api/heroes, /api/villains | Replace the whole roster (201, levels kept as given); delete all (204) |
| GET | /api/heroes/random, /api/villains/random | A random character; 404 when the roster is empty |
| GET | /api/{heroes,villains,narration,fights}/hello, /api/fights/hello/{heroes,villains,narration,locations} | Fixed `text/plain` greetings |
| POST | /api/fights | `{hero, villain, location?}` → 200, the stored fight. Hero wins if `heroLevel + rand(20) > villainLevel + rand(20)`, else villain if `heroLevel < villainLevel`, else a coin toss |
| GET | /api/fights | No parameters: all fights in creation order. With `page` and/or `size`: newest first, size clamped to 1..100, negative page = 0 |
| GET | /api/fights/{id} | The fight (24-hex id); 404 if absent. A fight stored without location reads back with `"location": {}` |
| GET | /api/fights/randomfighters | A random hero and villain from the rosters (`name, level, picture, powers`); fixed fallback fighters when a roster is empty |
| GET | /api/fights/randomlocation | One of the 31 seeded locations `{name, description, picture}` |
| POST | /api/fights/narrate, /api/fights/narrate/image | Narration text / `{imageUrl}`; validated (400) |
| POST | /api/narration, /api/narration/image | The narration service itself |
| WS | /stats/team | One message per fight: `{heroWins, villainWins, numberOfFights, heroWinRatio}` (cumulative) |
| WS | /stats/winners | One message per fight: top-10 `[{name, score}]` by number of wins, descending |

Seed data: 100 heroes, 100 villains, 31 locations (from the services' `deploy/db-init` scripts, copied to `startup/db-init/`).

## AI narration

The benchmark has no AI provider. `rest-narration` points at an unreachable endpoint (`QUARKUS_LANGCHAIN4J_OPENAI_BASE_URL=http://127.0.0.1:9/v1/`), so narration returns its fixed fallback text and the fights service returns its fallback image URL. A monolith must behave the same with no AI provider.

## Quirks asserted (marked `quirk`)

- POST of a hero with level 0 → 500 (villains → 400, because the 0.5 multiplier runs before validation).
- POST with an `id` in the body → 500; a roster replace containing ids → 500 and the roster is unchanged.
- PUT/PATCH with an `id` in the body updates **that** character instead of the one in the path.
- GET /api/fights/{malformed id} → 500.
- POST /api/narration accepts an empty body (200 fallback); POST /api/narration/image fails with 500 without a provider (the fights service wraps both with fallbacks).

## Statistics behaviour (original system)

- The Kafka consumer of event-statistics starts only when the first `/stats/winners` client connects; it then replays every fight since start-up and keeps running. A new client receives the latest value, if any, and then one message per fight. The suite's readiness check warms this up and tests only use deltas, so a monolith that computes statistics from start-up passes too.
- **Bug: the winner ranking follows only the first ~250 distinct winner names** (a concurrency limit in the per-name grouping). Later names never enter the ranking, and once enough fights by such names queue up, both streams stop. The suite keeps distinct winner names bounded (a pool of 12 fighter names plus seed characters), so repeated runs stay below the limit. Reset the system if it is ever exceeded.

## Not covered

- gRPC calls of grpc-locations other than "random location" (get all, by name, replace, delete) and the gRPC hello, which are not reachable over HTTP.
- The UI, OpenAPI documents, health and metrics endpoints, Kubernetes manifests.
- Exact error bodies (only status codes); fight ids and dates are checked for format only.

## Run

```bash
# 1. Build the jars (JDK 25) from the pinned source
docker run --rm -v "$PWD":/src -v ms117-m2:/root/.m2 -w /src maven:3.9-eclipse-temurin-25 \
  mvn -B -q package -DskipTests -pl event-statistics,grpc-locations,rest-fights,rest-heroes,rest-narration,rest-villains -am
# 2. Start (builds the images; set MS117_SRC to the source checkout if it is elsewhere)
cd startup && docker compose up -d --build --wait
# 3. Run
../../run_suite.sh MS117 http://127.0.0.1:20117
```

Reset: `docker compose down -v && docker compose up -d --wait`. Destructive tests (whole-roster replace and delete; each restores the roster with new ids): `RUN_DESTRUCTIVE=1`.

Suite: 208 tests (201 plus 7 destructive), about one minute per run.
