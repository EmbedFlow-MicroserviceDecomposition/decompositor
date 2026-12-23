# Functional test suites

Suites describe observable system behavior and run against application endpoints. Pin the suite revision and run it against the original services before using it as the acceptance criterion for a generated monolith. Use equivalent inputs, assertions, and initial state across both runs.

Keep active black-box suites in restricted storage. Run them from a separate process or environment whose source files the monolith implementer cannot read. Return pass or fail and sanitized diagnostics through the runner. Store only suite references and reports suitable for release in this directory.

## Suites on this branch

Black-box HTTP suites for benchmark pairs. Each suite runs against one `BASE_URL`, which can point at the original system's edge or at a generated monolith.

| ID | System | Tests | Status |
| --- | --- | --- | --- |
| MS020 | piggymetrics | 135 | Final, baseline 5/5 |
| MS021 | TeaStore | 100 | Final, baseline 6/6 |
| MS032 | event-sourcing-microservices-example | 78 | Final, baseline 5/5 |
| MS118 | LakesideMutual | 127 + 1 destructive | Final, baseline 10/10 |
| MS117 | quarkus-super-heroes | 201 + 7 destructive | Final, baseline 13/13 |
| MS114 | yas | about 650 (draft) | Parked: the pinned commit has a broken Spring Boot 4 upgrade |

Each `<ID>/` has `suite/` (pytest), `startup/` (how the original was started), `README.md` (public contract and run notes) and `baseline-report.txt`.

### Runner

`run_suite.sh <ID> <BASE_URL>` runs a suite and prints sanitized results only: opaque test IDs, outcome, a broad category and `METHOD /route`. Full logs go to `reports/`. It expects a virtual environment in `.venv/` beside it:

```bash
python3 -m venv .venv && .venv/bin/pip install -r MS021/suite/requirements.txt
```

The live runner is a private copy outside this repository. This branch holds the same files for the team and is not merged into `main`.
