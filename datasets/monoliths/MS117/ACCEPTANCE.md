# MS117 accepted pair

- Original: https://github.com/quarkusio/quarkus-super-heroes at `ae00455` (services: rest-heroes, rest-villains, rest-fights, rest-narration, grpc-locations, event-statistics).
- Monolith: `monolith/` in this directory (Quarkus 3.40.1, Java 25, PostgreSQL 18, MariaDB 11.5 and MongoDB 8). Start: see `STARTUP.md`. Narration runs with no AI provider, as in the suite's original deployment.
- Suite: `datasets/test_suites/MS117` at `24f6e3f` (201 tests plus 7 destructive), unchanged since its baseline on the original.
- Class mapping: `class-mapping.csv` (99 monolith classes, all Java: 89 mapped to an original service, 6 ported from the Kotlin classes of grpc-locations, 2 shared message classes replacing the Avro fight event and the protobuf location message, 2 new).
  - 28 of the mapped classes correspond to classes that the original generates at build time from each service's `openapi.yml`; they are not in the original source tree.
  - `fight.client.HeroRestClient` and `fight.client.Is404Exception` of rest-fights have no counterpart: the REST client to rest-heroes became an in-process call.

## Runs

| Run | Target | Result |
| --- | --- | --- |
| Baseline (13 runs) | original | all passed, see `datasets/test_suites/MS117/baseline-report.txt` |
| Implementer, fresh start | monolith | 201 passed, 0 failed, 7 destructive skipped (`RUN-REPORT.md`) |
| Implementer, no restart | monolith | 201 passed, 0 failed, 7 destructive skipped (`RUN-REPORT.md`) |
| Independent check, fresh build | monolith | 201 passed, 0 failed, 7 destructive skipped |
| Independent check, no restart | monolith | 201 passed, 0 failed, 7 destructive skipped |
| Independent check, reversed order | monolith | 201 passed, 0 failed, 7 destructive skipped |
| Independent check, with destructive tests | monolith | 208 passed, 0 failed |
| Independent check, after data reset | monolith | 201 passed, 0 failed, 7 destructive skipped |

Independent check on 2026-12-24: rebuilt from `STARTUP.md` with `docker compose up -d --build --wait`; the mapping lists every class under `monolith/src/main/java` exactly once, and `src/main` contains no Kotlin, protobuf or Avro sources.
