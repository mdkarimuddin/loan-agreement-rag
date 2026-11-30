from __future__ import annotations

from loanrag.embed import HashingEmbedder
from loanrag.store import MemoryIndex


def rrf(rank_lists: list[list[int]], k: int = 60) -> list[tuple[int, float]]:
    scores: dict[int, float] = {}
    for ranking in rank_lists:
        for rank, item in enumerate(ranking, start=1):
            scores[item] = scores.get(item, 0.0) + 1.0 / (k + rank)
    return sorted(scores.items(), key=lambda x: (-x[1], x[0]))


def hybrid_search(
    index: MemoryIndex,
    embedder: HashingEmbedder,
    query: str,
    *,
    per: int = 40,
    final: int = 6,
) -> list[tuple[int, float]]:
    q = embedder.embed([query], is_query=True)[0]
    vec = [i for i, _ in index.vector_search(q, per)]
    bm = [i for i, _ in index.bm25.search(query, per)]
    return rrf([vec, bm])[:final]


def doc_ids(chunks, ordered: list[int]) -> list[str]:
    seen: dict[str, None] = {}
    for i in ordered:
        seen.setdefault(chunks[i].doc_id, None)
    return list(seen)
