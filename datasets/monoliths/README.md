# Monoliths

Track generated monolith source directly in this repository under `datasets/monoliths/<system-id>/`. Native monoliths obtained from external repositories use pinned Git submodules at the corresponding system path.

For each generated monolith, record the upstream microservice revision, repeatable startup procedure, suite revision, acceptance status and class-to-original-service mapping. Link both the original-system baseline and monolith test results. Identify shared and unmapped classes explicitly, including infrastructure classes. Preserve applicable upstream licenses and attribution when reusing business code.

A pair is accepted after all required tests pass against both systems. Record any exclusions or incomplete results in the manifest. Keep build outputs and disposable working copies under the ignored `local/<system-id>/` directory or external artifact storage.
