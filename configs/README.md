# Experiment configuration

Store reproducible pipeline and benchmark settings here. Record the source revision, encoder and checkpoint revisions, clustering settings, and random seed in each run. Keep local paths and credentials in local configuration.

## Local semantic embeddings

Copy [models.example.json](models.example.json) into a local working directory and set the paths and revisions. Paths are resolved relative to the config. The example uses the same 8B backbone and LLM2Vec MNTP adapter for both views and applies the released MonoEmbed adapter to the class view. It also uses MonoEmbed's class retrieval instruction. Use fully materialized local checkpoints or snapshot directories and record the actual revisions.

Install the optional LLM2Vec runtime in a separate environment with a PyTorch build compatible with the workstation's driver. For example, CUDA 11.8 inference uses the following environment:

```sh
uv venv --python 3.12 runs/embedding-env
uv pip install --python runs/embedding-env/bin/python \
  --index-url https://download.pytorch.org/whl/cu118 'torch==2.7.1+cu118'
uv pip install --python runs/embedding-env/bin/python -e . 'numpy==1.26.4' \
  'llm2vec==0.1.8' 'transformers==4.40.2' 'peft==0.12.0' 'accelerate==0.34.2'
runs/embedding-env/bin/decompositor embed runs/extraction.json runs/models.json \
  --device cuda:0 --batch-size 1 --output runs/vectors.json
```

The optional runtime installation can be large. The command loads checkpoint files in offline mode and uses one encoder at a time. The model ID preserves LLM2Vec's original chat formatting when starting from a local checkpoint. Use smaller batches or shorter context if needed, and record those changes for comparable runs. The Basic scoring command can use the generated vectors without the LLM2Vec runtime.

The MonoEmbed adapter is available in the authors' [replication repository](https://github.com/khalsel/MonoEmbed-EMSE25-RP/tree/main/data/models/ME-llm2vec/340K) and [archived replication package](https://doi.org/10.6084/m9.figshare.28373498). The base checkpoint requires authorized access to [Meta Llama 3 8B Instruct](https://huggingface.co/meta-llama/Meta-Llama-3-8B-Instruct). [LLM2Vec MNTP adapter](https://huggingface.co/McGill-NLP/LLM2Vec-Meta-Llama-3-8B-Instruct-mntp)

The class encoder uses the MNTP tokenizer, a 512-token sequence limit and a 400-token document limit, following the released encoder configuration. Change `maxLength` and `docMaxLength` explicitly to run a different configuration.
