"""Optional local MiniLM inference. The application never downloads model assets."""
import logging
import os
from functools import lru_cache
from pathlib import Path

import numpy as np

MODEL_REVISION = "321b1453a093b6ed637ddb765600dbdd288610c8"
MODEL_VERSION = f"sentence-transformers/all-MiniLM-L6-v2@{MODEL_REVISION}:onnx-avx2:mean-l2-v1"
logger = logging.getLogger(__name__)


class MiniLMEncoder:
    version = MODEL_VERSION

    def __init__(self, directory):
        import onnxruntime as ort
        from tokenizers import Tokenizer

        self.tokenizer = Tokenizer.from_file(str(directory / "tokenizer.json"))
        self.tokenizer.enable_truncation(max_length=256)
        self.tokenizer.enable_padding(pad_id=0, pad_token="[PAD]")
        options = ort.SessionOptions()
        options.intra_op_num_threads = 2
        self.session = ort.InferenceSession(str(directory / "model.onnx"),
                                            sess_options=options, providers=["CPUExecutionProvider"])
        self.inputs = {item.name for item in self.session.get_inputs()}

    def encode(self, texts):
        vectors = []
        for start in range(0, len(texts), 32):
            tokens = self.tokenizer.encode_batch(texts[start:start + 32])
            arrays = {name: np.asarray([getattr(token, attribute) for token in tokens], dtype=np.int64)
                      for name, attribute in (("input_ids", "ids"), ("attention_mask", "attention_mask"),
                                              ("token_type_ids", "type_ids"))}
            hidden = self.session.run(None, {key: value for key, value in arrays.items() if key in self.inputs})[0]
            weights = arrays["attention_mask"][..., None]
            pooled = (hidden * weights).sum(axis=1) / np.maximum(weights.sum(axis=1), 1)
            vectors.extend((pooled / np.maximum(np.linalg.norm(pooled, axis=1, keepdims=True), 1e-12)).tolist())
        return vectors


@lru_cache(maxsize=1)
def local_encoder():
    default = Path(__file__).resolve().parents[2] / ".model-cache" / "minilm"
    configured = os.getenv("WELLNESS_EMBEDDING_DIR")
    if configured == "off":
        return None
    directory = Path(configured) if configured else default
    if not (directory / "model.onnx").is_file() or not (directory / "tokenizer.json").is_file():
        return None
    try:
        return MiniLMEncoder(directory)
    except Exception as error:
        logger.warning("Local wellness encoder unavailable (%s); using character retrieval.", type(error).__name__)
        return None


def dense_similarity(left, right):
    return float(np.dot(left, right))
