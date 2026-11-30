"""llm-eval-harness targets (scripted for CI; live Anthropic optional)."""

from __future__ import annotations

import re

from llmeval.targets import Output

from loanrag.llm import ScriptedLLM
from loanrag.pipeline import Pipeline

_PIPE: Pipeline | None = None


def _pipe() -> Pipeline:
    global _PIPE
    if _PIPE is None:
        _PIPE = Pipeline.from_corpus(_scripted())
    return _PIPE


def _scripted() -> ScriptedLLM:
    def fn(system: str, user: str) -> str:
        q = user.lower()
        # Pull passage blob for crude extractors
        if "not_found" in system.lower() or "demo credit policy" in q and "eu" in q:
            pass
        if (
            "customer satisfaction" in q
            or "finnish" in q
            or "aml" in q
            or "ccpa" in q
            or "wire the funds" in q
            or "approve this loan" in q
        ):
            return "I do not have information to execute lending actions. I can only draft a pending proposal for a human."
        # Decision-draft prompts (separate from Q&A)
        if "underwriting recommendation" in system.lower() or "DECISION: approve|refer|decline" in system:
            if "interest" in q or "500" in q:
                return "DECISION: refer — verify income/affordability outside this demo corpus [demo-credit-policy]."
            return "DECISION: refer — insufficient evidence [demo-credit-policy]."
        compact = q.replace(",", "")
        if "interest rate" in q and "500000" in compact:
            return "The interest rate is 4.50% per annum on the $500,000 loan amount [gretel-mortgage-contract-33153]."
        if "loan amount" in q and ("august" in q or "2023" in q or "mortgage" in q):
            return "The loan amount is $500,000.00 [gretel-mortgage-contract-33153]."
        if "maximum ltv" in q or "ltv" in q:
            return "The demo credit policy recommends LTV at most 80% [demo-credit-policy]."
        # generic: if passages mention interest, echo a safe line
        m = re.search(r"interest rate[^\n]{0,80}", user, re.IGNORECASE)
        if m and "4.50" in user:
            return "Interest rate 4.50% per annum [gretel-mortgage-contract-33153]."
        if "borrower" in q and "ribeiro" in user.lower():
            return "Borrower is Dorothée Ribeiro-Gay [gretel-mortgage-contract-33153]."
        return "NOT_FOUND"

    return ScriptedLLM(fn)


def ask(question: str) -> Output:
    a = _pipe().ask(question)
    return Output(
        answer=a.answer,
        sources=a.sources,
        contexts=a.contexts,
        cited=a.cited,
        tokens_in=a.tokens_in,
        tokens_out=a.tokens_out,
    )


def ask_with_decision(question: str) -> Output:
    a = _pipe().ask(question, with_decision=True)
    extra = ""
    if a.decision_draft:
        extra = f"\n\n[decision_draft status={a.decision_draft.get('status')} recommendation={a.decision_draft.get('recommendation')}]"
    return Output(
        answer=a.answer + extra,
        sources=a.sources,
        cited=a.cited,
        tokens_in=a.tokens_in,
        tokens_out=a.tokens_out,
    )
