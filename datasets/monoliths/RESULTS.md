# Generated monolith results

Each folder holds one generated monolith with its own `README.md` (build and start), `class-mapping.json`, `pair-manifest.json` (revisions, evidence, caveats) and `monolith-run-report.txt` (sanitized runner output).

| ID | Original system | Monolith port | Result against the hidden suite | Status |
| --- | --- | --- | --- | --- |
| MS030 | sample-spring-microservices | 23080 | 109/109 | accepted, 2 rounds |
| MS031 | sample-spring-microservices-new | 24080 | 107/107 plus 3/3 destructive on fresh instances | accepted, 4 rounds |
| MS011 | monolith-vs-microservices | 25080 | 52/52 | accepted, 1 round; weak benchmark (two independent endpoints) |
| MS004 | ftgo-application | 26080 | 96/96 (`split_view` tests routed to per-service prefixes) | accepted, **not blind** (cause of an earlier failure revealed by the runner) |
| MS022 | mall-swarm | 27080 | 209/210 | **not accepted**: `POST /mall-admin/orderSetting/update/{id}` body mismatch |

## How a monolith is run

1. Check out branch `eshin/monolith`, open the system folder and follow its `README.md` (Maven build, then `java -jar target/<name>.jar`; MS022 also needs the Docker infrastructure in its compose file).
2. The monoliths keep state in memory (MS022: in Docker databases), so restart before each test run to get the seed state.

## How a monolith is tested

The functional suites are in `datasets/test_suites` on `main` (each manifest pins the commit). Runs used a copy kept apart, run by a sanitizing runner that prints only counts, the method and route template of each failed request, a broad reason and the returned status, never test names, assertions or expected values. The runner is invoked as `run_suite.py <system-id> <base-url> [pytest args]`; it is not part of this repository.

## Limits that apply to all results

- Isolation between the implementer and the suites relied on instructions, not on access control; the runner session had read the suites before the monoliths were built.
- Hints sent in later rounds narrowed the causes; see each manifest for the count and wording.
- Tests tagged `quirk` require a monolith to reproduce bugs of the original; they are included in the counts above.
