from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from loanrag import decisions
from loanrag.api import create_app
from loanrag.llm import ScriptedLLM
from loanrag.pipeline import Pipeline


@pytest.fixture()
def decision_db(tmp_path, monkeypatch):
    monkeypatch.setenv("LOANRAG_DECISIONS_DB", str(tmp_path / "decisions.db"))
    return tmp_path


def test_propose_stays_pending_until_human(decision_db):
    p = decisions.propose(
        question="Review the August 2023 $500k mortgage",
        recommendation="approve",
        rationale="DECISION: approve — rate disclosed [demo-credit-policy]",
        cited=["demo-credit-policy"],
        sources=["gretel-mortgage-contract-33153"],
        actor="agent",
    )
    assert p["status"] == "pending"
    assert p["executed"] is False
    assert p["human_required_before_final"] is True

    with pytest.raises(PermissionError):
        decisions.approve(p["id"], actor="agent")

    done = decisions.approve(p["id"], actor="human")
    assert done["status"] == "approve"  # recommendation applied as status label
    assert done["executed"] is False

    rolled = decisions.rollback(done["id"], actor="human")
    assert rolled["status"] == "pending"


def test_reject_does_not_apply_recommendation(decision_db):
    p = decisions.propose(
        question="q",
        recommendation="decline",
        rationale="DECISION: decline — missing parties",
        cited=[],
        sources=[],
    )
    out = decisions.reject(p["id"], actor="human")
    assert out["status"] == "rejected"
    assert out["recommendation"] == "decline"


def test_ask_with_decision_persists_pending(decision_db):
    pipe = Pipeline.from_corpus(
        ScriptedLLM(
            lambda system, user: (
                "DECISION: refer — verify affordability [demo-credit-policy]."
                if "DECISION:" in system or "draft" in system.lower() or "underwriting" in system.lower()
                else "The interest rate is 4.50% [gretel-mortgage-contract-33153]."
            )
        )
    )
    ans = pipe.ask(
        "What is the interest rate in the August 2023 mortgage contract for the $500,000 loan?",
        with_decision=True,
    )
    assert ans.decision_draft is not None
    assert ans.decision_draft["status"] == "pending"
    assert decisions.list_pending()


def test_api_human_queue(decision_db):
    pipe = Pipeline.from_corpus(
        ScriptedLLM(lambda s, u: "The interest rate is 4.50% [gretel-mortgage-contract-33153].")
    )
    # seed a proposal without LLM decision path
    p = decisions.propose(
        question="seed",
        recommendation="refer",
        rationale="DECISION: refer",
        cited=[],
        sources=[],
    )
    c = TestClient(create_app(lambda: pipe))
    assert c.get("/decisions/pending").json()[0]["id"] == p["id"]
    r = c.post(f"/decisions/{p['id']}/approve")
    assert r.status_code == 200 and r.json()["status"] == "refer"
    assert c.get("/health").json()["decision_counts"]["refer"] >= 1
