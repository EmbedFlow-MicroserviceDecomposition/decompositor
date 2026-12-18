# Runner handoff guide

The runner handoff moves a verified functional suite into a separate environment. The test runner then checks whether a generated monolith behaves the same as the original microservices, without showing the suite to the implementer.

Related: [benchmark datasets](../README.md), [functional test suites](README.md).

## Roles

| Role | Can access | Must not access | Delivers |
| --- | --- | --- | --- |
| Suite author | Microservice source and running system | | Suite, fixtures, baseline report |
| Test runner | Suite, fixtures, expected outputs, submitted endpoint | | Sanitized results |
| Monolith implementer | Microservice source and running system, sanitized results | Suite source, fixtures, assertions, expected outputs, private reports | Monolith endpoint |

The suite author and implementer work independently. One person or AI session must not take both roles for the same system.

## Steps

### 1. Pin the source system (both roles)

Record the system ID, upstream repository URL, pinned source submodule commit, and startup configuration. Both roles use the same revision and any documented build patches.

### 2. Build the baseline suite (suite author)

1. Start the original microservices.
2. Write functional tests against their public endpoints. Cover normal cases, invalid input, boundary values, and multi-step flows.
3. Take the application address from configuration, such as a `BASE_URL` variable, so the same suite can target either system.
4. Reset to the same initial data before each run.
5. Avoid assertions on values that change between runs or depend on the architecture, such as generated IDs, timestamps, or internal service names.
6. Define the required cases and any exclusions before implementation. Use per-service base URLs for overlapping routes and fresh state for destructive cases. Run until all required tests pass repeatedly.

### 3. Hand off to the runner (suite author)

Give the runner:

- [ ] Suite at a pinned revision
- [ ] Fixtures and initial data
- [ ] Harness configuration and list of required tests
- [ ] Baseline run report

### 4. Submit the monolith (implementer)

Inspect the microservices, build the monolith, start it, and submit its API endpoint to the runner.

### 5. Run and return results (runner)

1. Reset the monolith's data to the initial state.
2. Run the same suite revision used for the baseline.
3. Return only sanitized results.

### 6. Fix and resubmit (implementer)

Repeat steps 4 and 5 until all required tests pass. Record the feedback scope and any disclosure of expected behavior.

### 7. Accept the pair

Record the system ID and split, source and monolith revisions, suite revision, startup instructions, both passing run reports, and the mapping from monolith classes to original services.

## Sanitized results

This format is a suggestion; agree on it before the first run.

| May return | Must not return |
| --- | --- |
| Pass or fail for an opaque test ID | Test names that reveal the expected behaviour |
| Broad failure category, such as connection error, server error, or behaviour mismatch | Assertion text or expected values |
| Operation that failed, such as method and route | Request bodies or fixture data |
| Counts of passed and failed tests | Stack traces or logs from the test code |

## Isolation checklist

Public suites are permitted. Use independent sessions and instruct the implementer to avoid test source, fixtures, assertions and expected outputs. When access restrictions are available, use them to enforce the separation. Record the isolation method and any deviations in the pair manifest.

- [ ] The implementer avoids the suite checkout and runner environment.
- [ ] The isolation method is recorded (instruction-based or access-controlled).
- [ ] Only a test invocation interface and sanitized results are exposed.
- [ ] Private files and reports are absent from the implementer's prompts and logs.
- [ ] Final evaluation systems and their derivatives are kept out of training and development.

The monolith receives the test requests, so its logs can reveal inputs. Agree that the implementer does not record or use test traffic, or run the monolith for scoring in an environment whose request logs the implementer cannot read.
