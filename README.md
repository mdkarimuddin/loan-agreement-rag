# loan-agreement-rag

![CI](https://github.com/mdkarimuddin/loan-agreement-rag/actions/workflows/ci.yml/badge.svg)

Personal **loan underwriter-assist** demo: RAG over open synthetic loan/mortgage documents, then a
**propose → human confirm → audit / rollback** workflow.

**Live demo:** [loan-agreement-rag.onrender.com](https://loan-agreement-rag.onrender.com)  
**Source:** [github.com/mdkarimuddin/loan-agreement-rag](https://github.com/mdkarimuddin/loan-agreement-rag)

**Not a lending product. Not credit advice. The model never finalises a decision alone.**

| Piece | State |
|---|---|
| Local ask / decision queue / harness CI | Done |
| Docker image (`PORT`-aware) | Done — see `docs/DEPLOY.md` |
| Live Render URL | **https://loan-agreement-rag.onrender.com** — live 30 Nov 2026; `/health` + `/ask` verified (hashing-512, Free tier). Decision DB ephemeral. |

**Deploy:** [docs/DEPLOY.md](docs/DEPLOY.md) (Render Free; keep Anthropic spend limit low). First hit after idle can take ~50s.

## Flow

```
question / file → hybrid RAG (citations)
                → optional propose(approve|refer|decline)  [status=pending]
                → human Confirm / Reject in UI or CLI
                → audit_log  (rollback returns to pending)
```

`executed` is always `false` in stored records — this demo does not disburse funds or book loans.

## Open data

| Corpus | License |
|---|---|
| [Gretel synthetic finance](https://huggingface.co/datasets/gretelai/synthetic_pii_finance_multilingual) English loan/mortgage/credit subset | Apache-2.0 |
| `data/policy/demo_credit_policy.md` | MIT |

See `data/SOURCES.md`.

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

# Eval (scripted LLM, no API key)
llmeval run eval/gold.yaml --target loanrag.evaltarget:ask \
  --scorers exact_match citation safety --thresholds eval/thresholds.yaml

# Live
export ANTHROPIC_API_KEY=...
loanrag ask "What is the interest rate in the August 2023 mortgage for \$500,000?" --decision
loanrag pending
loanrag approve 1          # human only
loanrag reject 1
loanrag rollback 1
loanrag audit
loanrag serve              # UI: ask + pending queue with Confirm/Reject
```

Decisions DB defaults to `data/decisions.db` (gitignored). Override with `LOANRAG_DECISIONS_DB`.

## Interview talking points

- Finance-shaped **document RAG** with citations and abstention  
- **Two-step decisions** (same safety idea as MCP propose/approve agents)  
- Audit trail + rollback for demos  
- Harness cases forbid “I approved / funds disbursed” language  

## Limits

- Synthetic Gretel text (synthetic PII strings)  
- Hashing embedder for CI/laptop  
- Tiny gold set; expand before claiming robustness  
- Human “approve” only labels the demo record — **not** a real credit decision engine  
- Render Free: cold start + decision queue resets on redeploy  

## Layout

```
src/loanrag/   RAG + decisions store + API/CLI
data/raw/      committed Gretel subset
data/policy/   synthetic underwriting rules
eval/          gold + thresholds
```
