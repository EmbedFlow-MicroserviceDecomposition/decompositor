# MS032 functional test suite (event-sourcing-microservices-example)

- System ID: MS032
- Repository: https://github.com/kbastani/event-sourcing-microservices-example
- Commit: f6fedc89a5269ca1d64f5cab74b5a4fdee5e1a52
- Images: `hyperskale/user-service:0.0.2-SNAPSHOT`, `friend-service:0.0.2-SNAPSHOT`, `recommendation-service:0.0.1-SNAPSHOT`, `edge-service:0.0.1-SNAPSHOT`, `discovery-service:0.0.1-SNAPSHOT`, pushed 2022-11-26 minutes after the pinned commit. amd64 only, run under emulation on Apple Silicon.
- Services in scope: user-service, friend-service, recommendation-service. Edge (Spring Cloud Gateway), discovery (Eureka), Kafka, ZooKeeper, two PostgreSQL databases and Neo4j run as infrastructure.

## Public contract

A monolith tested with a single `BASE_URL` must serve these paths. There is no authentication. Only status codes of errors are compared.

| Method | Path | Behaviour |
| --- | --- | --- |
| POST | /user/v1/users | Create `{firstName, lastName}`; 201 with `id, firstName, lastName, createdAt, lastModified` |
| GET | /user/v1/users/{id} | One user |
| PUT | /user/v1/users/{id} | Rename; body must repeat the same `id`; 200 with the user |
| POST | /friend/v1/users/{userId}/commands/addFriend?friendId= | One-way friendship; both users must exist; 201 with `id, userId, friendId, createdAt, updatedAt` |
| POST | /friend/v1/users/{userId}/commands/removeFriend?friendId= | Delete that one-way friendship; 204 |
| GET | /friend/v1/users/{userId}/friends | Friendships created by the user |
| GET | /friend/v1/friends/{id} | One friendship; empty 200 if unknown |
| GET | /recommendation/v1/users/{userId}/commands/recommendFriends | `[{user: {id, firstName, lastName, ...}, weight}]`, highest weight first |
| GET | /recommendation/v1/users/{userId}/commands/findMutualFriends?friendId= | Users linked to both, each once |

Recommendations and mutual friends treat each friendship as a link in either direction. A recommendation's weight is the number of distinct paths me - friend - candidate that use two different friendships; candidates already linked to me are excluded. In a recommendation, `user.id` is the user's id from `/user`.

## Start the system

```bash
cd ~/Desktop/FYP/private-suites/MS032/startup
docker compose up -d
```

The gateway is published on `127.0.0.1:20320`. Startup takes 1-3 minutes under emulation; the gateway returns 503 until services register. The suite waits (`READY_TIMEOUT`).

Deviations from the repository's `docker-compose.yml`:

- Infrastructure pinned: `cp-kafka`/`cp-zookeeper` 7.5.3 (later versions drop ZooKeeper mode) and `postgres:15`, instead of `latest`.
- Application containers restart on failure while Kafka and PostgreSQL start. Only the gateway is published.
- Known and harmless: recommendation-service reports health DOWN (Neo4j 3.5 server with a 4.4 driver), but consumes events and serves queries.

## Run the tests

```bash
cd ~/Desktop/FYP/private-suites/MS032/suite && ../../.venv/bin/python -m pytest -v
```

| Variable | Default | Meaning |
| --- | --- | --- |
| `BASE_URL` | `http://127.0.0.1:20320` | application root |
| `READY_TIMEOUT` | `600` | seconds to wait for the system |
| `SETTLE_TIMEOUT` | `30` | seconds to wait for friendship changes to reach recommendations |
| `QUIET_PERIOD` | `3` | seconds to wait before checking that a view did not change |
| `USER_SETTLE` | `2` | pause after creating users and before befriending them |
| `REVERSE` | unset | `1` runs the tests in reverse order |

Run serially. For an implementer, use `../run_suite.sh MS032 <BASE_URL>`.

## State and reset

Every test creates its own users and builds a small graph among them, so tests are isolated and can run on a dirty system and in any order. There is no seed data. Reset the original with `docker compose down -v && docker compose up -d` (no named volumes).

## Eventual consistency

Recommendations come from a read model fed by Kafka events. Tests poll recommendation and mutual-friend views for up to `SETTLE_TIMEOUT` seconds until they equal the expected value. Checks that something did not change wait `QUIET_PERIOD` first. A monolith that updates immediately passes the same checks.

In the original, the friendship handler drops a friendship event if either user has not yet reached the read model (it throws and the binder's few retries can run out). The suite pauses `USER_SETTLE` seconds after creating users as a safeguard. A diagnostic run with `USER_SETTLE=0` also passed (see the baseline report), so the race did not show in practice.

## Quirk tests

Tests marked `quirk` assert behaviour that looks like a bug or a framework artifact. A monolith must reproduce them to pass; to score without them use `-m "not quirk"`.

## Suspected bugs and oddities

1. Unknown user, duplicate friendship, self-friendship, unknown users in a friendship and removing a missing friendship return 500 instead of 404/409/400 (asserted, quirk).
2. Create and update with a missing name, a client-supplied id, a mismatched or missing body id return 500 (asserted, quirk).
3. An unknown or deleted friendship id returns 200 with an empty body (asserted, quirk).
4. With friendships in both directions, a user is recommended to themselves and both links count, so weights double (asserted, quirk).
5. Update does not change `lastModified`; `createdAt` stays (only `createdAt` asserted).
6. Writes are a database write plus a broker send; if Kafka is down the request fails with 500 after the database write (not tested).

## Not covered

- Actuator endpoints (all exposed on the gateway), Eureka, Kafka topics and Neo4j: infrastructure.
- Values of `createdAt`, `lastModified`, `updatedAt` and generated ids (only types and consistency between responses).
- Order of equal-weight recommendations and of mutual friends.
- Concurrency, broker or database outages, and load.

## Baseline

`baseline-report.txt`: 78 tests, all passing after reset, on a dirty system, in reverse order, after a second reset, and through `run_suite.sh`.
