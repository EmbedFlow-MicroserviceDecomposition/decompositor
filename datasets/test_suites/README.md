# Functional test suites

Suites describe observable system behavior and run against application endpoints. Pin the suite revision and run it against the original services before using it as the acceptance criterion for a generated monolith. Use equivalent inputs, assertions, initial state and required test selection across both runs.

Track authored suites under `datasets/test_suites/<system-id>/` when their contents are suitable for publication. Use the original source revision registered under `datasets/microservices/<system-id>/` for baseline runs. Existing startup guides use local clones until the corresponding submodules are registered.

The suite author and monolith implementer work independently. The implementer must avoid reading the tests, fixtures, assertions and expected outputs throughout generation and repair, including when the suite is publicly available. Conduct testing in a separate runner session and return only sanitized diagnostics. Record whether isolation was instruction-based or enforced through restricted access.

Configure per-service URLs for overlapping routes and use fresh instances for destructive tests where required. Record any excluded cases and their reasons in the pair manifest. See the [runner handoff guide](RUNNER_HANDOFF.md) for test execution and feedback.
