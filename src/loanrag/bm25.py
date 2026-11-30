from __future__ import annotations

import math
import re
from collections import Counter


def tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


class BM25:
    def __init__(self, corpus: list[list[str]], k1: float = 1.5, b: float = 0.75) -> None:
        self.k1, self.b = k1, b
        self.corpus = corpus
        self.N = len(corpus)
        self.avgdl = sum(len(d) for d in corpus) / max(1, self.N)
        self.df: Counter[str] = Counter()
        for doc in corpus:
            self.df.update(set(doc))
        self.idf = {
            t: math.log(1 + (self.N - df + 0.5) / (df + 0.5)) for t, df in self.df.items()
        }

    def search(self, query: str, k: int = 50) -> list[tuple[int, float]]:
        q = tokenize(query)
        scores = []
        for i, doc in enumerate(self.corpus):
            tf = Counter(doc)
            score = 0.0
            dl = len(doc) or 1
            for term in q:
                if term not in tf:
                    continue
                idf = self.idf.get(term, 0.0)
                f = tf[term]
                score += idf * (f * (self.k1 + 1)) / (f + self.k1 * (1 - self.b + self.b * dl / self.avgdl))
            scores.append((i, score))
        scores.sort(key=lambda x: -x[1])
        return scores[:k]
