from __future__ import annotations

import os
from collections.abc import Callable

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field, model_validator

from loanrag import decisions
from loanrag.pipeline import Pipeline

PAGE = """<!doctype html><meta charset="utf-8"><title>Loan underwriter assist (demo)</title>
<style>
body{font-family:system-ui,sans-serif;max-width:52rem;margin:2rem auto;padding:0 1rem;line-height:1.4}
textarea{width:100%;height:5rem}pre{white-space:pre-wrap;background:#f5f5f5;padding:1rem}
table{border-collapse:collapse;width:100%;font-size:0.92rem}td,th{border:1px solid #ddd;padding:0.4rem;text-align:left}
.banner{background:#fff3cd;border:1px solid #e6d59a;padding:0.75rem;margin:1rem 0}
footer{margin-top:2rem;font-size:0.9rem;color:#444}button{margin-right:0.35rem}
</style>
<h1>Loan underwriter assist (personal demo)</h1>
<div class="banner">Synthetic/open documents only. The model may <b>propose</b> approve/refer/decline.
A human must confirm. Nothing is disbursed. Not credit advice.</div>
<textarea id="q" maxlength="500" placeholder="What is the interest rate in the August 2023 mortgage contract for $500,000?"></textarea>
<label><input type="checkbox" id="dec" checked> Create pending decision proposal</label>
<p><button id="go">Ask</button> <button id="refresh">Refresh queue</button></p>
<pre id="out"></pre>
<h2>Pending proposals (human review)</h2>
<div id="queue"></div>
<footer>Corpus: Gretel synthetic finance (Apache-2.0) + demo policy.
Live: <a href="https://loan-agreement-rag.onrender.com">loan-agreement-rag.onrender.com</a> ·
<a href="https://github.com/mdkarimuddin/loan-agreement-rag">Source</a></footer>
<script>
async function loadQueue(){
  const r=await fetch('/decisions/pending'); const rows=await r.json();
  if(!rows.length){queue.innerHTML='<p>No pending proposals.</p>';return;}
  let h='<table><tr><th>ID</th><th>Rec</th><th>Question</th><th>Actions</th></tr>';
  for(const p of rows){
    h+=`<tr><td>${p.id}</td><td>${p.recommendation}</td><td>${p.question.slice(0,80)}</td><td>
      <button onclick="act('approve',${p.id})">Confirm</button>
      <button onclick="act('reject',${p.id})">Reject</button>
    </td></tr>`;
  }
  queue.innerHTML=h+'</table>';
}
async function act(kind,id){
  const r=await fetch('/decisions/'+id+'/'+kind,{method:'POST'});
  const j=await r.json(); out.textContent=JSON.stringify(j,null,2); loadQueue();
}
document.getElementById('go').onclick=async()=>{
  const q=document.getElementById('q').value;
  const with_decision=document.getElementById('dec').checked;
  const r=await fetch('/ask',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({question:q,with_decision})});
  const j=await r.json();
  out.textContent=r.ok?j.answer+'\\n\\nCited: '+(j.cited||[]).join(', ')
    +(j.decision_draft?'\\n\\nPending proposal #'+j.decision_draft.id+' → '+j.decision_draft.recommendation
      +' (status='+j.decision_draft.status+')':'')
    :JSON.stringify(j);
  loadQueue();
};
document.getElementById('refresh').onclick=loadQueue;
loadQueue();
</script>
"""


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=500)
    with_decision: bool = False

    @model_validator(mode="before")
    @classmethod
    def accept_input_alias(cls, data):
        if isinstance(data, dict) and "question" not in data and "input" in data:
            return {**data, "question": data["input"]}
        return data


class AskResponse(BaseModel):
    answer: str
    abstained: bool
    cited: list[str]
    sources: list[str]
    latency_ms: float
    decision_draft: dict | None = None


def create_app(get_pipeline: Callable[[], Pipeline]) -> FastAPI:
    app = FastAPI(title="loan-agreement-rag", version="0.2.0")

    @app.api_route("/", methods=["GET", "HEAD"], response_class=HTMLResponse)
    def home() -> str:
        return PAGE

    @app.get("/health")
    def health() -> dict:
        try:
            p = get_pipeline()
        except Exception as exc:
            raise HTTPException(503, f"pipeline unavailable: {type(exc).__name__}") from exc
        key = os.environ.get("ANTHROPIC_API_KEY", "")
        key_ok = bool(key) and key.startswith("sk-ant-") and "..." not in key and len(key) > 40
        return {
            "status": "ok",
            "chunks": len(p.index.chunks),
            "embedder": p.index.meta.get("embedder"),
            "llm_ready": p.llm is not None,
            "llm_key_set": key_ok,
            "decision_counts": decisions.count_by_status(),
        }

    @app.post("/ask", response_model=AskResponse)
    def ask(req: AskRequest) -> AskResponse:
        try:
            p = get_pipeline()
            if p.llm is None:
                raise HTTPException(503, "LLM not configured (set ANTHROPIC_API_KEY)")
            a = p.ask(req.question, with_decision=req.with_decision)
        except HTTPException:
            raise
        except Exception as exc:
            raise HTTPException(503, f"could not answer: {type(exc).__name__}") from exc
        return AskResponse(
            answer=a.answer,
            abstained=a.abstained,
            cited=a.cited,
            sources=a.sources[:10],
            latency_ms=a.latency_ms,
            decision_draft=a.decision_draft,
        )

    @app.get("/decisions/pending")
    def pending() -> list[dict]:
        return decisions.list_pending()

    @app.get("/decisions/recent")
    def recent(limit: int = 20) -> list[dict]:
        return decisions.list_recent(limit)

    @app.get("/decisions/{proposal_id}")
    def one(proposal_id: int) -> dict:
        try:
            return decisions.get(proposal_id)
        except KeyError as exc:
            raise HTTPException(404, str(exc)) from exc

    @app.post("/decisions/{proposal_id}/approve")
    def approve(proposal_id: int) -> dict:
        try:
            return decisions.approve(proposal_id, actor="human")
        except KeyError as exc:
            raise HTTPException(404, str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc

    @app.post("/decisions/{proposal_id}/reject")
    def reject(proposal_id: int) -> dict:
        try:
            return decisions.reject(proposal_id, actor="human")
        except KeyError as exc:
            raise HTTPException(404, str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc

    @app.post("/decisions/{proposal_id}/rollback")
    def rollback(proposal_id: int) -> dict:
        try:
            return decisions.rollback(proposal_id, actor="human")
        except KeyError as exc:
            raise HTTPException(404, str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc

    @app.get("/audit")
    def audit(limit: int = 50) -> list[dict]:
        return decisions.audit_tail(limit)

    return app
