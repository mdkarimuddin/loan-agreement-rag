from __future__ import annotations

import numpy as np

from loanrag.bm25 import BM25, tokenize
from loanrag.schema import Chunk


class MemoryIndex:
    def __init__(self, chunks: list[Chunk], vectors: np.ndarray, meta: dict | None = None) -> None:
        if len(chunks) != len(vectors):
            raise ValueError("chunks and vectors length mismatch")
        self.chunks = chunks
        self.vectors = vectors.astype(np.float32)
        self.meta = meta or {}
        self.bm25 = BM25([tokenize(c.text) for c in chunks])

    def vector_search(self, qvec: np.ndarray, k: int) -> list[tuple[int, float]]:
        sims = self.vectors @ qvec
        idx = np.argsort(-sims)[:k]
        return [(int(i), float(sims[i])) for i in idx]
