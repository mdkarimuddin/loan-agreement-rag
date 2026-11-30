from __future__ import annotations

import os
from typing import Protocol


class LLM(Protocol):
    def complete(self, system: str, user: str) -> tuple[str, int, int]:
        """Return (text, tokens_in, tokens_out)."""


class ScriptedLLM:
    def __init__(self, fn) -> None:
        self.fn = fn

    def complete(self, system: str, user: str) -> tuple[str, int, int]:
        text = self.fn(system, user)
        return text, 10, max(1, len(text.split()))


class AnthropicLLM:
    def __init__(self, model: str | None = None) -> None:
        import anthropic

        self.client = anthropic.Anthropic()
        self.model = model or os.environ.get("LOANRAG_MODEL", "claude-sonnet-5-5")

    def complete(self, system: str, user: str) -> tuple[str, int, int]:
        resp = self.client.messages.create(
            model=self.model,
            max_tokens=800,
            system=system,
            messages=[{"role": "user", "content": user}],
        )
        text = "".join(b.text for b in resp.content if b.type == "text")
        return text, resp.usage.input_tokens, resp.usage.output_tokens
