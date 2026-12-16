import numpy as np


def normalize_rows(vectors: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    return np.divide(vectors, norms, out=np.zeros_like(vectors), where=norms != 0)


def fuse(structural: np.ndarray, classes: np.ndarray, pooled_methods: np.ndarray) -> np.ndarray:
    semantic = np.hstack((normalize_rows(classes), normalize_rows(pooled_methods)))
    return np.hstack((normalize_rows(semantic), normalize_rows(structural)))
