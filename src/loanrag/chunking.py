from __future__ import annotations

from loanrag.schema import Chunk, Doc


def chunk_docs(docs: list[Doc], words: int = 220, overlap: int = 40) -> list[Chunk]:
    chunks: list[Chunk] = []
    for doc in docs:
        toks = doc.text.split()
        if not toks:
            continue
        start = 0
        ord_ = 0
        while start < len(toks):
            end = min(len(toks), start + words)
            piece = " ".join(toks[start:end])
            chunks.append(Chunk(id=f"{doc.id}#c{ord_}", doc_id=doc.id, text=piece, ord=ord_))
            ord_ += 1
            if end >= len(toks):
                break
            start = max(end - overlap, start + 1)
    return chunks
