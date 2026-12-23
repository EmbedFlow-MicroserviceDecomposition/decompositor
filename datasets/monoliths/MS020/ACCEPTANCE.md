# MS020 accepted pair

- Original: https://github.com/sqshq/piggymetrics at `6bb2cf9` (services: auth-service, account-service, statistics-service, notification-service).
- Monolith: `monolith/` in this directory (Spring Boot 2.7, JDK 17, MongoDB 4.4 and an nginx stub for the exchange rates API). Start: see `STARTUP.md`.
- Suite: `datasets/test_suites/MS020` at `b67eb5a` (135 tests), unchanged since its baseline on the original.
- Class mapping: `class-mapping.csv` (81 monolith classes: 62 mapped to an original service, 1 shared class merged from two services, 18 new). The four original `*Application` classes have no counterpart; `com.piggymetrics.MonolithApplication` replaces them.

## Runs

| Run | Target | Result |
| --- | --- | --- |
| Baseline | original | 135 passed, see `datasets/test_suites/MS020/baseline-report.txt` |
| Implementer, fresh start | monolith | 135 passed, 0 failed (`RUN-REPORT.md`) |
| Implementer, no restart | monolith | 135 passed, 0 failed (`RUN-REPORT.md`) |
| Independent check, fresh build | monolith | 135 passed, 0 failed |
| Independent check, no restart | monolith | 135 passed, 0 failed |
| Independent check, reversed order | monolith | 135 passed, 0 failed |
| Independent check, after data reset | monolith | 135 passed, 0 failed |

Independent check on 2026-12-23: rebuilt from `STARTUP.md` with `docker compose up -d --build`; the mapping lists every class under `monolith/src/main/java` exactly once and every original class except the four application classes.
