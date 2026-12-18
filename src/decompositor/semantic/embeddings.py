import os
from importlib.metadata import version
from pathlib import Path

import numpy as np


def _local_directory(value: str, root: Path) -> Path:
    path = (root / value).resolve()
    if not path.is_dir():
        raise ValueError(f"Expected a local checkpoint directory: {path}")
    return path


def encode_local(extraction: dict, config: dict, root: Path, device: str, batch_size: int) -> dict:
    """Run frozen LLM2Vec-compatible models without resolving remote checkpoints."""
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    try:
        import torch
        from llm2vec import LLM2Vec
        from peft import PeftModel
        from transformers import AutoTokenizer
    except ImportError as exc:
        raise ValueError("Local inference requires the optional LLM2Vec runtime. See the README.") from exc

    if device.startswith("cuda") and not torch.cuda.is_available():
        raise ValueError("CUDA is unavailable in this Python environment")
    dtype = torch.float32 if device == "cpu" else torch.float16

    def encode(entries: list[dict], spec: dict) -> tuple[dict[str, list[float]], int]:
        model = _local_directory(spec["model"], root)
        adapters = [_local_directory(path, root) for path in spec.get("adapters", [])]
        max_length = spec.get("maxLength", 512)
        if type(max_length) is not int or max_length < 8:
            raise ValueError("maxLength must be an integer of at least 8")
        doc_max_length = spec.get("docMaxLength", min(400, max_length))
        if type(doc_max_length) is not int or not 1 <= doc_max_length <= max_length:
            raise ValueError("docMaxLength must be a positive integer no larger than maxLength")
        encoder = LLM2Vec.from_pretrained(
            str(model), local_files_only=True, max_length=max_length,
            doc_max_length=doc_max_length, pooling_mode="mean",
            torch_dtype=dtype, device_map={"": device}, attn_implementation="eager",
        )
        if spec.get("tokenizer"):
            tokenizer = AutoTokenizer.from_pretrained(
                str(_local_directory(spec["tokenizer"], root)), local_files_only=True,
            )
            tokenizer.pad_token = tokenizer.eos_token
            tokenizer.padding_side = "left"
            encoder.tokenizer = tokenizer
        for index, adapter in enumerate(adapters):
            adapted = PeftModel.from_pretrained(
                encoder.model, str(adapter), local_files_only=True,
            )
            # Merge the MNTP adapter before loading MonoEmbed's contrastive adapter.
            # Keep the latter active, as the original inference script does.
            if len(adapters) > 1 and index == len(adapters) - 1:
                encoder.model = adapted
            else:
                encoder.model = adapted.merge_and_unload(safe_merge=True)
        if spec.get("modelId"):
            # LLM2Vec chooses its chat formatting by the original model identifier.
            encoder.model.config._name_or_path = spec["modelId"]
        encoder.eval()
        with torch.inference_mode():
            if entries:
                instruction = spec.get("instruction", "")
                texts = [entry["text"] for entry in entries]
                if instruction:
                    texts = [[instruction, text, 0] for text in texts]
                vectors = encoder.encode(
                    texts,
                    batch_size=batch_size, device=device, convert_to_numpy=True, show_progress_bar=False,
                )
                if not np.isfinite(vectors).all():
                    raise ValueError("The semantic encoder returned nonfinite vectors")
                return dict(zip((entry["id"] for entry in entries), vectors.tolist(), strict=True)), vectors.shape[1]
        return {}, encoder.model.config.hidden_size

    classes = extraction["classes"]
    class_vectors, _ = encode(classes, config["classes"])
    if device.startswith("cuda"):
        torch.cuda.empty_cache()
    method_vectors, method_dimension = encode(
        [method for entry in classes for method in entry["methods"]], config["methods"],
    )
    return {
        "schemaVersion": 1,
        "models": {view: config[view]["revision"] for view in ("classes", "methods")},
        "classVectors": class_vectors,
        "methodVectors": method_vectors,
        "methodDimension": method_dimension,
        "encoding": {
            "device": device, "dtype": str(dtype), "batchSize": batch_size, "poolingMode": "mean",
            "runtime": {
                package: version(package) for package in ("torch", "transformers", "peft", "llm2vec")
            },
            "views": {
                view: {
                    "maxLength": config[view].get("maxLength", 512),
                    "docMaxLength": config[view].get(
                        "docMaxLength", min(400, config[view].get("maxLength", 512)),
                    ),
                    "instruction": config[view].get("instruction", ""),
                    "modelId": config[view].get("modelId"),
                }
                for view in ("classes", "methods")
            },
        },
    }


def _matrix(vectors: dict, ids: list[str]) -> np.ndarray:
    if set(vectors) != set(ids):
        raise ValueError("Vector IDs must match the extracted IDs for their view")
    if not ids:
        return np.empty((0, 0), dtype=np.float64)
    matrix = np.asarray([vectors[item] for item in ids], dtype=np.float64)
    if matrix.ndim != 2 or not matrix.shape[1] or not np.isfinite(matrix).all():
        raise ValueError("Expected nonempty, equal-length, finite embedding vectors")
    return matrix


def pool_vectors(classes: list[dict], artifact: dict) -> tuple[np.ndarray, np.ndarray]:
    if artifact.get("schemaVersion") != 1:
        raise ValueError("Expected a version 1 semantic embedding artifact")
    class_matrix = _matrix(artifact["classVectors"], [entry["id"] for entry in classes])
    methods = [method["id"] for entry in classes for method in entry["methods"]]
    method_matrix = _matrix(artifact["methodVectors"], methods)
    dimension = artifact["methodDimension"]
    if type(dimension) is not int or dimension < 1 or (methods and dimension != method_matrix.shape[1]):
        raise ValueError("Invalid method embedding dimension")

    pooled = np.zeros((len(classes), dimension), dtype=np.float64)
    offset = 0
    for index, entry in enumerate(classes):
        count = len(entry["methods"])
        if count:
            pooled[index] = method_matrix[offset:offset + count].mean(axis=0)
            offset += count
    return class_matrix, pooled
