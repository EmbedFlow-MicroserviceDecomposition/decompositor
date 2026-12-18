import importlib.util
import os
from pathlib import Path
import tempfile
import unittest

import numpy as np

from decompositor.semantic.embeddings import encode_local, pool_vectors


@unittest.skipUnless(importlib.util.find_spec("llm2vec"), "Optional LLM2Vec runtime required")
class SemanticRuntimeTests(unittest.TestCase):
    def test_local_backbone_and_adapter_stack(self):
        import torch
        from peft import LoraConfig, get_peft_model
        from tokenizers import Tokenizer
        from tokenizers.models import WordLevel
        from tokenizers.pre_tokenizers import Whitespace
        from transformers import LlamaConfig, LlamaModel, PreTrainedTokenizerFast

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            words = ["[UNK]", "[PAD]", "[BOS]", "[EOS]", "class", "Store", "void", "save"]
            tokenizer = Tokenizer(WordLevel(dict(zip(words, range(len(words)))), unk_token="[UNK]"))
            tokenizer.pre_tokenizer = Whitespace()
            fast = PreTrainedTokenizerFast(
                tokenizer_object=tokenizer, unk_token="[UNK]", pad_token="[PAD]",
                bos_token="[BOS]", eos_token="[EOS]", model_input_names=["input_ids", "attention_mask"],
            )
            base = root / "base"
            fast.save_pretrained(base)
            torch.manual_seed(42)
            model = LlamaModel(LlamaConfig(
                vocab_size=len(words), hidden_size=32, intermediate_size=64,
                num_hidden_layers=1, num_attention_heads=4, num_key_value_heads=2,
                max_position_embeddings=64, pad_token_id=fast.pad_token_id,
                bos_token_id=fast.bos_token_id, eos_token_id=fast.eos_token_id,
            ))
            model.save_pretrained(base)
            for name in ("mntp", "contrastive"):
                adapted = get_peft_model(
                    LlamaModel.from_pretrained(base),
                    LoraConfig(r=4, lora_alpha=8, target_modules=["q_proj", "v_proj"]),
                )
                with torch.no_grad():
                    for parameter_name, parameter in adapted.named_parameters():
                        if "lora_B" in parameter_name:
                            parameter.normal_(std=0.01)
                adapted.save_pretrained(root / name)

            config = {
                "classes": {
                    "model": "base", "tokenizer": "base", "adapters": ["mntp", "contrastive"],
                    "instruction": "class", "modelId": "meta-llama/Meta-Llama-3-8B-Instruct",
                    "maxLength": 32, "revision": "random-test-weights",
                },
                "methods": {
                    "model": "base", "adapters": ["mntp"], "maxLength": 32,
                    "revision": "random-test-weights",
                },
            }
            classes = [
                {"id": "Store", "text": "class Store", "methods": [{"id": "save()", "text": "void save"}]},
                {"id": "Empty", "text": "class Empty", "methods": []},
            ]
            artifact = encode_local(
                {"classes": classes}, config, root,
                device=os.environ.get("DECOMPOSITOR_TEST_DEVICE", "cpu"), batch_size=1,
            )
            semantic, pooled = pool_vectors(classes, artifact)
            self.assertEqual(semantic.shape, (2, 32))
            self.assertEqual(pooled.shape, (2, 32))
            self.assertTrue(np.isfinite(semantic).all())
            self.assertTrue(np.any(pooled[0]))
            np.testing.assert_array_equal(pooled[1], np.zeros(32))
