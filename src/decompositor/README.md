# Decomposition pipeline

The [root README](../../README.md#decomposition-designs) shows how Basic and Full produce decompositions. Encoder outputs share the same class IDs, so each component can be evaluated independently.

## Training

### Structural pretraining

```mermaid
flowchart TD
 A["Training monoliths"] --> B["JavaParser"]
 B --> C["Class dependency graph"]
 C --> D["Leiden communities"]
 D --> E["Anchor and positive from one community, negative from another"]
 B --> F["Program and resource graph with CALL and CRUD edges"]
 D -->|Community-derived features| G["TripleBound graph encoder"]
 F --> G
 G --> H["Decoder reconstructs node and edge features"]
 G --> I["Look up the three class vectors"]
 E --> I
 I --> J["Triplet loss"]
 H --> K["Reconstruction loss"]
 J --> L["Update encoder and decoder"]
 K --> L
 L --> M["Save structural encoder and graph feature schema"]
```

**Structural branch.** Extend extraction to program and resource nodes with CALL and CRUD edges. For each training monolith, run Leiden on its class dependency graph. Sample an anchor and a distinct positive from the same community and a negative from another community in that monolith. Singleton communities can supply negatives. When no valid triplet exists, use that graph for reconstruction only. Train TripleBound’s graph autoencoder with node and edge reconstruction and the Leiden-derived triplet objective. Save the resolution, seed and feature schema with the checkpoint. For the proposed inference path, annotate each class-to-class edge with whether its endpoints share a Leiden community. This feature works across monoliths even when community IDs change. Apply the same feature construction during pretraining and inference. Leiden supplies training signals. The downstream clustering stage determines the final services. [TripleBound methodology](https://arxiv.org/html/2609.11212v1#S3)

### Semantic class pretraining

```mermaid
flowchart TD
 A["Released MonoEmbed checkpoint"] --> B{"Compatible class encoder with validated retrieval quality?"}
 B -->|Yes| C["Reuse class encoder checkpoint"]
 B -->|No| D["Initialize candidate class embedding model"]
 E["Separate microservice systems with service labels"] --> F["Class text triplets: same-service positive, other-service negative"]
 F --> G["Encode triplets and compute contrastive loss"]
 D --> G
 G --> H["Train class projection and validate on separate systems"]
 H --> C
 C --> I["Save class encoder, tokenizer and preprocessing settings"]
```

**Semantic branch.** The method branch uses a plain frozen embedding model, with CodeRankEmbed as the current candidate. Gated pooling is learned during overall training. For class context, first reproduce MonoEmbed with its released checkpoint and test plain CodeRankEmbed on the same development systems. Inspect the checkpoint for any independently transferable component. Its LLM2Vec-specific adapter and CodeRankEmbed have different backbones, so direct adapter loading is an unsuitable default. Accept a reusable component only if it also preserves class-retrieval quality. If transfer fails and class adaptation is needed, train a CodeRankEmbed projection on class triplets from separate microservice systems. Sample the anchor and positive from one service and the negative from another. Check whether MonoEmbed’s published triplet IDs can be mapped back to source before generating new triplets. [MonoEmbed replication package](https://github.com/khalsel/MonoEmbed-EMSE25-RP) · [CodeRankEmbed model card](https://huggingface.co/nomic-ai/CodeRankEmbed)

### Overall differentiable training on monoliths

```mermaid
flowchart TD
 A["Unlabelled training monolith"] --> B["Parse source and compute Leiden features"]
 B --> C["Pretrained structural and semantic encoders"]
 C -->|Method vectors| D["Trainable gated method pooling"]
 C -->|Structural and class-text vectors| E["Trainable view projections and softmax attention"]
 D --> E
 E --> F["Fused class vectors"]
 F --> G["Smooth pairwise co-membership probabilities"]
 F -->|Detached vectors| H["Build candidate agglomerative cuts"]
 B -->|Static metric inputs| I["Score eligible cuts with exact CDQ"]
 H --> I
 I --> J["Fixed same-service and different-service pair targets from best cut"]
 G --> K["Pairwise cross-entropy loss"]
 J --> K
 K -.->|Gradient update| D
 K -.->|Gradient update| E
```

**Proposed training objective.** Start with frozen encoders. For each class, use gated attention to weight its methods. Project the structural, class-text and pooled-method vectors to a common dimension, apply softmax over the available views and take their weighted sum. Mask the method view for classes without methods.

Exact CDQ scores discrete partitions. One implementable surrogate is to generate eligible cuts on a training monolith, select the highest-CDQ cut, and hold its pair assignments fixed for an update. Sample both within-cluster and cross-cluster pairs. Predict their co-membership from fused-vector cosine similarity using a sigmoid with a trainable scale and bias. Backpropagate binary cross-entropy through those parameters, the view projections and both attention layers. Refresh candidate cuts between training rounds and select the checkpoint by exact CDQ on separate development monoliths. This trains against CDQ-selected targets without requiring service labels for overall training.

## Metric definitions

The static metrics score a class-to-service partition using the dependency graph, call pairs, class counts, and exposed operations. Let `K` be the number of candidate services and `N` the number of assigned classes.

| Metric | How to compute it | Range | Preferred direction |
| --- | --- | --- | --- |
| **SM** · Structural Modularity | Subtract the mean cross-service dependency density from the mean within-service dependency density. For a service with `nᵢ` classes, divide its internal directed edge count by `nᵢ²`. For each unordered pair of services, divide the directed edge count across both directions by `2 × nᵢ × nⱼ`. | −1 to 1 | Higher |
| **IFN** · Interface Number | For each service, count the distinct classes invoked by a caller in another service. Average those counts across services. | 0 to `N / K` for a given partition | Lower |
| **ICP** · Inter-partition Communication | Divide the number of distinct directed static caller–callee pairs crossing service boundaries by the total number of such pairs. Use 0 for a graph with no call pairs and record the call-pair count alongside it. | 0 to 1 | Lower |
| **NED** · Non-Extreme Distribution | Divide the number of services outside the inclusive **5–47 class** interval by `K`. Empty services count as outside the interval. | 0 to 1 | Lower |
| **CHD** · Cohesion at Domain Level | For each service, average the pairwise Jaccard similarity of normalized domain terms across its exposed operations. Average the resulting service scores. | 0 to 1 | Higher |
| **CHM** · Cohesion at Message Level | For each pair of exposed operations, average the Jaccard similarities of their parameter-type sets and their return-type sets. Average across operation pairs within each service, then across services. | 0 to 1 | Higher |
| **BCP** · Business Context Purity | Average the Shannon entropy in bits of the use-case execution distribution within each service. This metric requires workload traces. Report it as unavailable for static-only runs. | 0 to log₂ of the number of use cases | Lower |

Jaccard similarity is the size of the intersection divided by the size of the union. For CHD and CHM, record how the scorer identifies exposed operations, handles empty inputs, and applies cohesion defaults when a service has too few operations for pairwise comparison. Keep those conventions fixed across runs.

Basic defines exposed operations as extracted methods with an incoming cross-service call. Domain terms come from the method name and Javadoc. Jaccard similarity of two empty sets is 1, and a service with fewer than two exposed operations has CHD and CHM of 1. ICP counts distinct directed class-level caller–callee pairs. Basic scores every cut with between 2 and `N - 1` services from one average-linkage Euclidean hierarchy. Cuts with IFN and ICP both 0 and CHD 1 are excluded from CDQ selection, since the default cohesion score coincides with the absence of cross-service calls. Every candidate retains its metrics and eligibility in the report. If all cuts are excluded, the CLI reports an error. A CDQ tie among eligible cuts favors fewer services. Hierarchical clustering stores pairwise distances, so memory grows quadratically with the number of classes.

Use the static ICP definition and recalibrated NED bounds above when reproducing this project's scores. For background on the metrics and their bounds, see the [companion research repository on GitHub](https://github.com/yumyum-web/fyp-paper-1/blob/main/METRIC_BOUNDS_PROOFS.md).

## CDQ and evaluation

CDQ is the weighted sum of the four utilities below. A larger CDQ is better.

| Utility | Definition | Weight |
| --- | --- | --- |
| IFN | `1 / (1 + ln(1 + IFN))` | 0.20734 |
| ICP | `1 − ICP` | 0.18615 |
| NED | `1 − NED` | 0.27509 |
| CHD | `CHD` | 0.33142 |

Select model checkpoints on development monoliths. For final evaluation, report the four raw CDQ metrics, their utilities, and the combined score. Include SM, CHM, cluster sizes, and connectivity. Where reliable reference labels exist, report agreement with the original service assignments.

## Implementation sequence

Start with the Basic CLI and shared extraction contract. Land Leiden pre-clustering and the TripleBound port as a structural replacement. Evaluate the class encoder and CodeRankEmbed method encoder independently. Introduce gated method pooling and softmax view attention as separate changes, scoring each against the preceding configuration. Build reference pairs in parallel using the [dataset workflow](../../datasets/). The TripleBound source repository and pinned revision are still open.
