# Benchmark datasets

Use the same stable system ID for the microservice source, accepted monolith, test suite, and class mapping. Maintain a versioned pair manifest for each accepted system. Include these fields:

| Field | Record |
| --- | --- |
| System and split | Stable ID and intended training, development, or final evaluation use |
| Source | Microservice repository, commit, and configuration used for the baseline run |
| Monolith | Source path, repository revision and startup configuration |
| Suite | Suite path, commit, required cases and harness configuration |
| Evidence | Baseline and monolith run reports, including pass status |
| Class mapping | Monolith class IDs mapped to original services, with shared or unmapped classes identified |

## Creating a pair

```mermaid
flowchart TD
    A["Pinned microservice source"] --> B["Suite author inspects and starts the services"]
    B --> C["Create and validate functional tests against original services"]
    C -->|Passing baseline and pinned suite| D["Independent test runner"]
    A --> E["Implementer independently inspects the services"]
    E --> F["Generate or fix the monolith"]
    F --> G["Start monolith and submit endpoint"]
    G --> D
    D --> H{"All required tests pass?"}
    H -->|Fail with sanitized diagnostics| F
    H -->|Pass| I["Record accepted pair, test reports and class mapping"]
```

1. The suite author inspects the original microservice system, starts it, and builds a functional suite against the running system. Run the suite to establish a passing baseline and record the version.
2. The monolith implementer independently inspects the microservice system, builds the monolith, and starts it. Submit the application endpoint to the test runner.
3. The runner executes the baseline suite against the monolith. The implementer receives pass or fail and sanitized diagnostics, and must avoid accessing suite source, fixtures, assertions and expected outputs throughout the repair cycle. Use independent sessions. Suites may be publicly available, provided the implementer follows these instructions. Record whether isolation was instruction-based or enforced by access controls.
4. Repeat implementation changes and testing until all required cases pass. Save the passing run and class mapping in the pair manifest. Keep incomplete pairs with their actual results and limitations, and mark their acceptance status accordingly.

Decide which tests are required before generation and use the same selection for the original and monolith runs. Where original services expose identical paths with different response bodies, configure service-specific base URLs or prefixes for the monolith. Run destructive tests separately with fresh state when needed. Record excluded cases and the reasons for exclusion, and document any feedback that disclosed the cause or expected behavior of a failing case.

## Storage and revisions

| Content | Location and versioning |
| --- | --- |
| Original microservice source | Pinned upstream Git submodule at `microservices/<system-id>/` |
| External native monolith | Pinned upstream Git submodule at `monoliths/<system-id>/` |
| Generated monolith | Source tracked directly at `monoliths/<system-id>/` |
| Authored functional suite | Files tracked directly at `test_suites/<system-id>/` when suitable for publication |
| Pair manifest, mapping and acceptance evidence | Tracked files in the generated monolith directory, with references to the baseline evidence |
| External tool source | Pinned upstream Git submodule under `../third_party/` |
| Build outputs, private fixtures and large generated triplets | Ignored `local/` directories or external artifact storage |

Initialize registered submodules with `git submodule update --init --recursive`. A Git submodule records the upstream repository and exact source revision in the parent commit. Use the upstream GitHub URL in manifests and record applicable build patches separately. The existing source-system startup guides use local clones and require migration to registered submodules.

Store any restricted suite files where the suite author and runner can access them. Keep public suites and releasable reports in the repository. Use explicit service IDs in class mappings and identify shared or unmapped classes, including infrastructure classes.
