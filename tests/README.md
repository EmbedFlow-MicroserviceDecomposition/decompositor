# Project tests

This directory is for Python unit and integration tests for the decomposition tool. Java tests belong in `extractor/src/test/java/`. Acceptance suites for source systems and generated monoliths are described in the [benchmark suite guide](../datasets/test_suites/).

Run the checks from the project root. The integration test uses synthetic vectors and requires no model downloads.

```sh
mvn -f extractor/pom.xml verify
DECOMPOSITOR_EXTRACTOR_JAR=extractor/target/extractor-0.1.0.jar \
  uv run --locked python -m unittest discover -s tests -v
```

The optional semantic runtime test creates a tiny random Llama checkpoint and two LoRA adapters locally. With the [embedding environment](../configs/README.md#local-semantic-embeddings) installed, run it on a CUDA GPU without downloading weights.

```sh
DECOMPOSITOR_TEST_DEVICE=cuda:0 runs/embedding-env/bin/python -m unittest discover -s tests -p 'test_semantic_runtime.py' -v
```
