# FYP Decompositor

FYP Decompositor is a research project that identifies candidate microservice boundaries in Java monoliths. It combines static dependencies with class and method semantics, then scores candidate partitions using Composite Decomposition Quality (CDQ). The intended output is a decomposition report with class-to-service assignments and metric scores.

The Basic pipeline can extract Java source and decompose it using local semantic checkpoints or a supplied embedding artifact. Full and the benchmark dataset are planned.

## Getting started

Use Python 3.12, [uv](https://docs.astral.sh/uv/), JDK 17 or newer, and Maven 3.9 or newer. The Java build targets Java 17.

From the repository root, install the Python package and check both builds.

```sh
uv sync --locked
uv run --locked decompositor --help
mvn -f extractor/pom.xml verify
```

### Run Basic

Pass each Java package root, such as `src/main/java`, to the extractor. All source roots are resolved together.

```sh
mkdir -p runs
java -jar extractor/target/extractor-0.1.0.jar runs/extraction.json path/to/monolith/src/main/java
uv run --locked decompositor basic runs/extraction.json runs/vectors.json \
  --source-revision MONOLITH_COMMIT --output runs/report.json
```

The Basic command consumes `vectors.json` generated against that exact extraction. Generate it on the same machine or on a workstation and copy it back with the extraction. See the [local embedding setup](configs/#local-semantic-embeddings) and [artifact formats](schemas/). The report includes the chosen partition, scores for every candidate cut, and the source and embedding provenance.

## Decomposition designs

### Basic

```mermaid
flowchart TD
    EXT_DEV[Developer / Architect]
    EXT_OUT[Evaluation / Architecture Team]
    P1([JavaParser])
    P2([node2vec])
    P3([Frozen MonoEmbed])
    P4([Plain LLM2Vec])
    P5([Class-level Mean Pooling])
    P6([L2 Normalized Concatenation])
    P7([L2 Normalized Concatenation])
    P8([CDQ Guided<br/>Agglomerative Clustering])
    EXT_DEV -->|Monolith Source Code| P1
    P1 -->|Class Dependency Graph| P2
    P1 -->|Class Text| P3
    P1 -->|Method Text| P4
    P2 -->|Structural Vectors| P7
    P3 -->|Pure Semantic Class Vectors| P6
    P4 -->|Semantic Method Vectors| P5
    P5 -->|Pooled Semantic Class Vectors| P6
    P6 -->|Combined Semantic Vectors| P7
    P7 -->|Combined Vectors| P8
    P8 -->|Microservice Decomposition Report| EXT_OUT
```

Basic fits node2vec on the input graph and uses frozen semantic checkpoints. Mean-pool method vectors by declaring class. For a class without methods, use a zero method vector. L2-normalize each input to the two concatenations and leave zero vectors at zero. This setup requires no offline training.

### Full

```mermaid
flowchart TD
 A["Developer / architect"] -->|Monolith source code| B["JavaParser"]
 B -->|Class dependency graph| C["Leiden pre-clustering"]
 B -->|Typed graph| D["Pretrained TripleBound"]
 C -->|Coarse communities| D
 B -->|Class text| E["Contrastively adapted class encoder"]
 B -->|Method text| F["Method embedding model"]
 F -->|Method vectors| G["Gated attention pooling per class"]
 D -->|Structural vectors| H["Softmax view attention per class"]
 E -->|Semantic class vectors| H
 G -->|Pooled method vectors| H
 H -->|Combined class vectors| I["CDQ-guided agglomerative clustering"]
 B -->|Static inputs for CDQ| I
 I -->|Microservice decomposition report| J["Evaluation / architecture team"]
```

Full uses a pretrained TripleBound graph encoder, a contrastively adapted class encoder, and a frozen method encoder. Gated attention pools method vectors by class. Softmax attention combines the structural, class-text, and pooled-method views. See the [pretraining and optimization designs](src/decompositor/#training) for the training diagrams and the proposed gradient objective.

### Shared decisions

- JavaParser exports versioned data keyed by fully qualified class IDs and method signatures. Both designs use the same class assignment and report formats. See the [data contracts](schemas/).

- Agglomerative clustering builds a hierarchy from the fused vectors. Compute exact CDQ for eligible nontrivial cuts and report the highest-scoring partition. Save the raw metrics, utilities, selected service count, assignments, source and model revisions, configuration, and seed. See the [metric definitions](src/decompositor/README.md#metric-definitions).

- Keep Basic runnable as components from Full are introduced. Compare each replacement using the same development systems and scoring configuration.

## Repository layout

| Path | Purpose |
| --- | --- |
| [extractor](extractor/) | JavaParser-based static extraction |
| [src/decompositor](src/decompositor/) | Python CLI, structural and semantic encoders, fusion, clustering, and scoring |
| [schemas](schemas/) | Versioned formats for Java-to-Python data and decomposition reports |
| [datasets](datasets/) | Source systems, monoliths, functional test suites, and triplet generation |
| [configs](configs/) | Reproducible pipeline and experiment settings |
| [tests](tests/) | Tests for this repository |
| [third_party](third_party/) | Pinned upstream source integrations |

## Benchmark data

A benchmark pair consists of an original microservice system and a generated monolith. A test author develops and validates a functional suite against the running original system. The implementer independently reads the original source and builds the monolith. A black-box runner executes the same suite against the monolith and returns results while keeping suite source, fixtures, and expected outputs private. The pair is accepted after all required tests pass. The benchmark record links the versions of both systems, the suite, both run reports, and the original service membership of mapped classes. See the [dataset guide](datasets/).

Assign splits by original system so a generated monolith or derived triplet stays with its source. Keep reference pairs for final evaluation apart from training and development inputs.

## Contributing

Run the setup checks above after a build change. Add Python tests under [tests](tests/) and Java tests under `extractor/src/test/java/` when contributing behavior. Document the source revision, configuration, and seed for experiments. Check upstream terms before redistributing benchmark source or checkpoints.
