# Functional test suites

Suites describe observable system behavior and run against application endpoints. Pin the suite revision and run it against the original services before using it as the acceptance criterion for a generated monolith. Use equivalent inputs, assertions, and initial state across both runs.

Keep active black-box suites in restricted storage. Run them from a separate process or environment whose source files the monolith implementer cannot read. Return pass or fail and sanitized diagnostics through the runner. Store only suite references and reports suitable for release in this directory.
