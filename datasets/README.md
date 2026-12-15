# Benchmark datasets

Use the same stable system ID for the microservice source, accepted monolith, test suite, and class mapping. Maintain a versioned pair manifest for each accepted system. Include these fields:

| Field | Record |
| --- | --- |
| System and split | Stable ID and intended training, development, or final evaluation use |
| Source | Microservice repository, commit, and configuration used for the baseline run |
| Monolith | Repository or artifact reference, revision, and startup configuration |
| Suite | Suite revision and harness configuration |
| Evidence | Baseline and monolith run reports, including pass status |
| Class mapping | Monolith class IDs mapped to original services, with shared or unmapped classes identified |

## Creating a pair

```mermaid
flowchart TD
    A["Pinned microservice source"] --> B["Suite author inspects and starts the services"]
    B --> C["Create and validate functional tests against original services"]
    C -->|Passing baseline and pinned suite| D["Private test runner"]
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
3. The runner executes the baseline suite against the monolith. The implementer can see pass or fail and sanitized diagnostics. The runner keeps the suite source, fixtures, assertions, and expected outputs private throughout the repair cycle.
4. Repeat implementation changes and testing until all required cases pass. Save the passing run and class mapping in the pair manifest.

Store large or restricted working copies under each category's ignored `local/` directory or in an external artifact store. Store the private suite in a location accessible to the test runner and suite author. Commit public metadata and redistributable fixtures when appropriate.
