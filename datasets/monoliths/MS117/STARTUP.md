# MS117 super heroes monolith: build and start

The six services of quarkus-super-heroes (`rest-heroes`, `rest-villains`, `rest-fights`, `rest-narration`,
`grpc-locations`, `event-statistics`, commit `ae00455c01a7a50d89ae8f1db99483abd27abe25`) run as one Quarkus 3.40.1
application (Java 25) in `monolith/`.

## Start (Docker, recommended)

Requires Docker with Compose. The image build compiles the application with Maven inside the container (JDK 25), so no
local JDK is needed.

```bash
cd monolith
docker compose up -d --build --wait
```

- Base URL: **http://127.0.0.1:20127**
- The `--wait` returns when the application reports ready (`/q/health/ready`).
- Stop: `docker compose down` (keeps data) or `docker compose down -v` (deletes data).

Containers started by `monolith/docker-compose.yml`:

| Service | Image | Purpose |
|---|---|---|
| `app` | built from `monolith/Dockerfile` | the monolith, port 20127 published on 127.0.0.1 |
| `postgres` | `postgres:18` | databases `heroes_database` (user `superman`) and `villains_database` (user `superbad`) |
| `locations-db` | `mariadb:11.5` | database `locations_database` (user `locations`) |
| `fights-db` | `mongo:8` | database `fights` (user `superfight`) |

## Reset data

The databases are seeded on the first start of an empty volume:

- heroes, villains and locations from the original `deploy/db-init/initialize-tables.sql` of each service (copied to
  `monolith/db-init/`);
- fights start empty, as in the original deployment (which does not run the rest-fights Liquibase seed).

To return to freshly seeded data, recreate the volumes and restart:

```bash
cd monolith
docker compose down -v
docker compose up -d --wait
```

Statistics (`/stats/team`, `/stats/winners`) are kept in memory and start from zero on every application start.

## Endpoints

- REST: `/api/heroes`, `/api/villains`, `/api/fights`, `/api/narration` (same paths, methods and payloads as the original
  services behind their edge).
- WebSockets: `ws://127.0.0.1:20127/stats/team` and `ws://127.0.0.1:20127/stats/winners`.
- Health: `/q/health`, `/q/health/ready`, `/q/health/live`.

## Configuration

All settings are in `monolith/src/main/resources/application.properties`. The ones that can be overridden with
environment variables (as `docker-compose.yml` does):

| Variable | Default | Meaning |
|---|---|---|
| `HEROES_DB_URL` | `postgresql://localhost:5432/heroes_database` | reactive URL of the heroes database |
| `HEROES_DB_USERNAME` / `HEROES_DB_PASSWORD` | `superman` / `superman` | |
| `VILLAINS_DB_URL` | `jdbc:postgresql://localhost:5432/villains_database` | JDBC URL of the villains database |
| `VILLAINS_DB_USERNAME` / `VILLAINS_DB_PASSWORD` | `superbad` / `superbad` | |
| `LOCATIONS_DB_URL` | `jdbc:mariadb://localhost:3306/locations_database` | JDBC URL of the locations database |
| `LOCATIONS_DB_USERNAME` / `LOCATIONS_DB_PASSWORD` | `locations` / `locations` | |
| `FIGHTS_DB_URL` | `mongodb://superfight:superfight@localhost:27017/fights` | MongoDB connection string |
| `NARRATION_OPENAI_ENABLED` | `false` | `quarkus.langchain4j.openai.enable-integration` of the narration service |
| `NARRATION_OPENAI_BASE_URL` | `http://127.0.0.1:9/v1/` | `quarkus.langchain4j.openai.base-url` (unreachable on purpose) |
| `OPENAI_API_KEY` | `change-me` | not set in the benchmark |

**Narration endpoint setting**: as in the original benchmark deployment, narration runs with no provider: the OpenAI
integration is disabled, the endpoint points to the unreachable `http://127.0.0.1:9/v1/`, and no API key is set. Narration
therefore answers with its built-in fallback narration, image generation fails, and the fights service returns its
fallback image, exactly as the original does.

The HTTP port is `quarkus.http.port=20127`; to use another port, pass `-Dquarkus.http.port=<port>` (or set
`QUARKUS_HTTP_PORT`) and change the published port in `docker-compose.yml`.

## Build without Docker

With JDK 25 and Maven 3.9+:

```bash
cd monolith
mvn -B package -DskipTests
java -jar target/quarkus-app/quarkus-run.jar
```

This needs the three databases reachable on localhost (see the defaults above), for example by starting only the
database containers: `docker compose up -d --wait postgres locations-db fights-db` and publishing their ports.
