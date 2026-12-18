# Data contracts

## Version 1 artifacts

| Artifact | Fields |
| --- | --- |
| Java extraction | `schemaVersion`, `classes` with fully qualified `id`, class `text`, and nested `methods`. Methods have `id`, `text`, `name`, `domainText`, `parameterTypes`, and `returnType`. `edges` carry `source`, `target`, and `kind`. CALL edges also carry `targetMethod`. `unresolved` counts unresolved references by kind. |
| Semantic embeddings | `schemaVersion`, `extractionSha256` for the exact extraction bytes, the `models` provenance object with `classes` and `methods` revisions, `classVectors`, `methodVectors`, and `methodDimension`. Each vector map uses the IDs from the extraction. Each view has a fixed dimension. |
| Basic report | `schemaVersion`, `pipeline`, `assignments` keyed by class ID, `serviceCount`, `serviceSizes`, `crossServiceEdges`, `metrics`, `utilities`, `cdq`, and `candidateCuts` with an `eligible` flag for each cut. Provenance includes both input hashes, the optional source revision, model versions, run configuration, and unresolved counts. |

All three artifacts use JSON. The embeddings can be created on another machine using the same extraction file.
