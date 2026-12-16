# Experiment configuration

Store reproducible pipeline and benchmark settings here. Record the source revision, encoder and checkpoint revisions, clustering settings, and random seed in each run. Keep local paths and credentials in local configuration.

## Local semantic embeddings

Copy [models.example.json](models.example.json) into a local working directory and set the paths and revisions. Paths are resolved relative to the config. The example uses the same 8B backbone and LLM2Vec MNTP adapter for both views and applies the released MonoEmbed adapter to the class view. It also uses MonoEmbed's class retrieval instruction. Use fully materialized local checkpoints or snapshot directories and record the actual revisions.

Install the optional LLM2Vec runtime in a separate environment with a PyTorch build for the workstation. For example, from the project checkout, an environment with access to its package index can use:

```sh
uv run --with 'llm2vec==0.1.8' --with 'transformers==4.44.2' --with 'peft==0.12.0' \
  decompositor embed runs/extraction.json runs/models.json \
  --device cuda:0 --batch-size 1 --output runs/vectors.json
```

The optional runtime installation can be large. The command loads checkpoint files in offline mode and uses one encoder at a time. Use a smaller batch or shorter context if needed and record those changes for comparable runs. The Basic scoring command can use the generated vectors without the LLM2Vec runtime. [MonoEmbed replication package](https://github.com/khalsel/MonoEmbed-EMSE25-RP) · [LLM2Vec](https://github.com/McGill-NLP/llm2vec)
