from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Doc:
    id: str
    title: str
    text: str
    source: str = ""
    doc_type: str = ""
    meta: dict = field(default_factory=dict)


@dataclass
class Chunk:
    id: str
    doc_id: str
    text: str
    ord: int = 0


@dataclass
class Answer:
    answer: str
    abstained: bool
    cited: list[str]
    sources: list[str]
    contexts: list[str]
    latency_ms: float = 0.0
    tokens_in: int = 0
    tokens_out: int = 0
    decision_draft: dict | None = None
