# Triplet generation

Keep sampling code and dataset manifests here. Class-semantic pretraining uses service-labelled source systems. Select a distinct anchor and positive from one service and a negative from another. Structural pretraining uses Leiden communities computed per training monolith. Select the anchor and positive within one community and a negative from another community of the same monolith.

Record the source split, revisions, label source, class IDs, and sampler seed. Assign splits by original system before sampling. Store generated triplets under `local/` or in an external artifact store.
