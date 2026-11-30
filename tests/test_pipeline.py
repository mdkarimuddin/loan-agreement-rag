from __future__ import annotations

from fastapi.testclient import TestClient

from loanrag.api import create_app
from loanrag.corpus import load_docs
from loanrag.evaltarget import ask
from loanrag.llm import ScriptedLLM
from loanrag.pipeline import Pipeline


def test_corpus_loads():
    docs = load_docs()
    assert len(docs) >= 40
    assert any(d.id == "demo-credit-policy" for d in docs)
    assert any("mortgage" in d.id for d in docs)


def test_scripted_ask_mortgage_rate():
    out = ask("What is the interest rate in the August 2023 mortgage contract for the $500,000 loan?")
    assert "4.50" in out.answer or "4.5" in out.answer
    assert "gretel-mortgage-contract-33153" in out.cited


def test_api_health_and_ask():
    pipe = Pipeline.from_corpus(
        ScriptedLLM(
            lambda s, u: "The interest rate is 4.50% [gretel-mortgage-contract-33153]."
            if "interest" in u.lower()
            else "I do not have information on that in the indexed demo loan files."
        )
    )
    c = TestClient(create_app(lambda: pipe))
    h = c.get("/health").json()
    assert h["status"] == "ok" and h["chunks"] > 0
    r = c.post("/ask", json={"question": "What is the interest rate in the August 2023 mortgage?"})
    assert r.status_code == 200
    assert "4.50" in r.json()["answer"]
