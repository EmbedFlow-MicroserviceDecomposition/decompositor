# MS032 monolith: build and start

The monolith merges `user-service`, `friend-service` and `recommendation-service` of
event-sourcing-microservices-example (commit `f6fedc8`) into one Spring Boot 2.7.5 / WebFlux application.
It serves the gateway's public API at one base URL: `/user/...`, `/friend/...`, `/recommendation/...`.

## Components

| Container  | Image                         | Purpose                                              | Published port       |
|------------|-------------------------------|------------------------------------------------------|----------------------|
| `app`      | `ms032-monolith:latest` (built from `monolith/Dockerfile`) | the application              | `127.0.0.1:20330`    |
| `postgres` | `postgres:15`                 | tables `users` and `friend` (Liquibase, at startup)  | not published        |
| `neo4j`    | `neo4j:3.5.0` (linux/amd64)   | friendship graph for recommendations (same version as the original) | not published |

The Neo4j 3.5.0 image is amd64 only. On Apple Silicon it runs under emulation, and its first start takes about 30 seconds.

## Start (Docker, recommended)

```bash
cd monolith
docker compose up -d --build
```

The base URL is `http://127.0.0.1:20330`. The application is ready when
`curl -s http://127.0.0.1:20330/user/actuator/health` returns `{"status":"UP"}`.

Stop with `docker compose down`.

## Reset data

```bash
cd monolith
docker compose down -v && docker compose up -d
```

`-v` drops the Postgres and Neo4j volumes. On the next start, Liquibase recreates the empty `users` and `friend`
tables, and the graph starts empty. Ids start again at 1.

## Build and run without Docker for the app

Requires JDK 17+ and Maven, plus a reachable Postgres and Neo4j 3.5.

```bash
cd monolith
mvn -DskipTests package
POSTGRES_HOST=localhost POSTGRES_PASSWORD=example NEO4J_URI=bolt://localhost:7687 \
  java -Duser.timezone=UTC -jar target/social-network-monolith.jar
```

## Configuration (environment variables)

| Variable            | Default                  | Meaning                                         |
|---------------------|--------------------------|-------------------------------------------------|
| `SERVER_PORT`       | `20330`                  | public HTTP port                                |
| `MANAGEMENT_PORT`   | `20331`                  | internal Spring Boot actuator port (not published) |
| `POSTGRES_HOST`     | `localhost`              | Postgres host (`postgres` in compose)           |
| `POSTGRES_PORT`     | `5432`                   | Postgres port                                   |
| `POSTGRES_DB`       | `postgres`               | database name                                   |
| `POSTGRES_USER`     | `postgres`               | user                                            |
| `POSTGRES_PASSWORD` | `example`                | password                                        |
| `NEO4J_URI`         | `bolt://localhost:7687`  | Neo4j bolt URI, no authentication (`bolt://neo4j:7687` in compose) |

The JVM and Postgres both run in UTC, so timestamps serialize exactly as in the original (`...+00:00`).

## Notes on behaviour

- **Events:** the Kafka events between services are delivered in-process and synchronously. Recommendations and
  mutual friends therefore reflect a write as soon as its HTTP response returns.
- **Health:** `/user/actuator/health`, `/friend/actuator/health`, `/recommendation/actuator/health` and
  `/actuator/health` behave as they did through the gateway. The recommendation health is `DOWN` (503) in the
  original as well: Boot 2.7's Neo4j health check fails against Neo4j 3.5.

## Removed original classes

These original classes have no class of their own in the monolith (see also `class-mapping.csv`):

| Original service       | Original class                                   | Replaced by |
|------------------------|--------------------------------------------------|-------------|
| user-service           | `io.example.UserServiceApplication`              | `io.example.MonolithApplication` (single entry point) |
| user-service           | `io.example.UserServiceApplication$StreamConfig` | `io.example.shared.messaging.MessagingConfiguration` (in-process `Source` instead of the Kafka binding) |
| friend-service         | `io.example.FriendServiceApplication`            | `io.example.MonolithApplication`; the load-balanced `WebClient.Builder` bean is no longer needed because `UserClient` calls `UserService` in-process |
| friend-service         | `io.example.FriendServiceApplication$StreamConfig` | `io.example.shared.messaging.MessagingConfiguration` (in-process `Source` instead of the Kafka binding) |
| recommendation-service | `io.example.RecommendationService` (its `main` method only) | `io.example.MonolithApplication`; the class itself is kept as `io.example.recommendation.RecommendationService` (configuration) |
| recommendation-service | `io.example.domain.user.UserSink`                | `io.example.shared.messaging.UserEventBridge` |
| recommendation-service | `io.example.domain.friend.FriendSink`            | `io.example.shared.messaging.FriendEventBridge` |
