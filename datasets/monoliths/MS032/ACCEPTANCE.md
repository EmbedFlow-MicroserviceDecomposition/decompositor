# MS032 accepted pair

- Original: https://github.com/kbastani/event-sourcing-microservices-example at `f6fedc8` (services: user-service, friend-service, recommendation-service).
- Monolith: `monolith/` in this directory (Spring Boot 2.7.5 WebFlux, JDK 17, Postgres 15 and Neo4j 3.5.0). Start: see `STARTUP.md`.
- Suite: `datasets/test_suites/MS032` at `b67eb5a` (78 tests), unchanged since its baseline on the original.
- Class mapping: `class-mapping.csv` (40 monolith classes: 31 mapped to an original service, 1 shared class merged from two services, 8 new). Original classes without a counterpart are listed in `STARTUP.md`.

## Runs

| Run | Target | Result |
| --- | --- | --- |
| Baseline (5 runs) | original | 78 passed, see `datasets/test_suites/MS032/baseline-report.txt` |
| Implementer, fresh start | monolith | 78 passed, 0 failed (`RUN-REPORT.md`) |
| Implementer, no restart | monolith | 78 passed, 0 failed (`RUN-REPORT.md`) |
| Independent check, fresh build | monolith | 78 passed, 0 failed |
| Independent check, no restart | monolith | 78 passed, 0 failed |
| Independent check, reversed order | monolith | 78 passed, 0 failed |
| Independent check, after data reset | monolith | 78 passed, 0 failed |

Independent check on 2026-12-19: rebuilt from `STARTUP.md` with `docker compose up -d --build`; the mapping lists every class under `monolith/src/main/java` exactly once.
