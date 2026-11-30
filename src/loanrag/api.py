from __future__ import annotations

from collections.abc import Callable

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field, model_validator

from loanrag.pipeline import Pipeline

PAGE = """<!doctype html><meta charset="utf-8"><title>Loan agreement RAG (demo)</title>
<style>body{font-family:system-ui,sans-serif;max-width:46rem;margin:2rem auto;padding:0 1rem}
textarea{width:100%;height:5rem}pre{white-space:pre-wrap;background:#f5f5f5;padding:1rem}
footer{margin-top:2rem;font-size:0.9rem;color:#444}</style>
<h1>Loan agreement RAG (personal demo)</h1>
<p>Synthetic/open loan documents with citations. Not credit advice. Decisions are drafts for a human.</p>
<textarea id="q" maxlength="500" placeholder="What is the interest rate in the August 2023 mortgage contract for $500,000?"></textarea>
<label><input type="checkbox" id="dec"> Draft decision (pending human review)</label>
<p><button id="go">Ask</button></p><pre id="out"></pre>
<footer>Corpus: Gretel synthetic finance docs (Apache-2.0) + local demo policy.
<a href="https://github.com/mdkarimuddin/loan-agreement-rag">Source</a></footer>
<script>
document.getElementById('go').onclick=async()=>{
const q=document.getElementById('q').value;
const with_decision=document.getElementById('dec').checked;
const r=await fetch('/ask',{method:'POST',headers:{'Content-Type':'application/json'},
body:JSON.stringify({question:q,with_decision})});
const j=await r.json();out.textContent=r.ok?j.answer+'\\n\\nCited: '+(j.cited||[]).join(', ')
+(j.decision_draft?'\\n\\nDecision draft: '+JSON.stringify(j.decision_draft,null,2):'')
:JSON.stringify(j)}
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
    app = FastAPI(title="loan-agreement-rag", version="0.1.0")

    @app.get("/", response_class=HTMLResponse)
    def home() -> str:
        return PAGE

    @app.get("/health")
    def health() -> dict:
        try:
            p = get_pipeline()
        except Exception as exc:
            raise HTTPException(503, f"pipeline unavailable: {type(exc).__name__}") from exc
        return {
            "status": "ok",
            "chunks": len(p.index.chunks),
            "embedder": p.index.meta.get("embedder"),
            "llm_ready": p.llm is not None,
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

    return app
