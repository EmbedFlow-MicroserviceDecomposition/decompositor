# Microservice source systems

Register external microservice repositories as Git submodules at `datasets/microservices/<system-id>/`, pinned to the revision used for the baseline. Record the upstream GitHub URL, license, service membership and startup configuration. Keep any required build patches with the corresponding suite and record their use.

From the repository root, initialize registered sources with:

```sh
git submodule update --init --recursive datasets/microservices
```

Existing suite startup guides currently use local clones and will need to be updated when their sources are registered as submodules. Store disposable build working copies and generated outputs under the ignored `local/<system-id>/` directory.

Use the same system ID in the monolith, test-suite and triplet manifests.
