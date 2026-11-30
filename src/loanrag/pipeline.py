from __future__ import annotations

import time

from loanrag.answer import ask_llm, draft_decision
from loanrag.chunking import chunk_docs
from loanrag.corpus import load_docs
from loanrag.embed import HashingEmbedder
from loanrag.llm import LLM
from loanrag.retrieve import doc_ids, hybrid_search
from loanrag.schema import Answer
from loanrag.store import MemoryIndex


class Pipeline:
    def __init__(self, index: MemoryIndex, embedder: HashingEmbedder, llm: LLM | None = None) -> None:
        self.index = index
        self.embedder = embedder
        self.llm = llm

    @classmethod
    def from_corpus(cls, llm: LLM | None = None) -> Pipeline:
        docs = load_docs()
        chunks = chunk_docs(docs)
        embedder = HashingEmbedder(512)
        vectors = embedder.embed([c.text for c in chunks])
        index = MemoryIndex(chunks, vectors, {"embedder": embedder.name, "n_docs": len(docs)})
        return cls(index, embedder, llm)

    def ask(self, question: str, *, with_decision: bool = False) -> Answer:
        if self.llm is None:
            raise RuntimeError("no LLM configured")
        t0 = time.perf_counter()
        hits = hybrid_search(self.index, self.embedder, question)
        chunks = [self.index.chunks[i] for i, _ in hits]
        ans = ask_llm(self.llm, question, chunks)
        ans.sources = doc_ids(self.index.chunks, [i for i, _ in hits])
        if with_decision and not ans.abstained:
            draft = draft_decision(self.llm, question, chunks)
            # Persist as pending only — humans must approve/reject via CLI or API.
            from loanrag import decisions

            stored = decisions.propose(
                question=question,
                recommendation=draft["recommendation"],
                rationale=draft["rationale"],
                cited=draft.get("cited") or ans.cited,
                sources=ans.sources,
                actor="agent",
            )
            ans.decision_draft = stored
        ans.latency_ms = (time.perf_counter() - t0) * 1000
        return ans
