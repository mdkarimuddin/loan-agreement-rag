# loan-agreement-rag

![CI](https://github.com/mdkarimuddin/loan-agreement-rag/actions/workflows/ci.yml/badge.svg)

Personal demo: **RAG over open synthetic loan / mortgage / credit documents**, with article-style
`[doc-id]` citations and an optional **decision draft** (`approve` / `refer` / `decline`) that always
stays `pending_human_review`.

**Not a lending product. Not credit advice. Not bank production.**

## Open data used

| Corpus | License | Role |
|---|---|---|
| [Gretel synthetic PII finance](https://huggingface.co/datasets/gretelai/synthetic_pii_finance_multilingual) — English loan/mortgage/credit subset (40 docs committed under `data/raw/`) | Apache-2.0 | Agreement / application text |
| `data/policy/demo_credit_policy.md` | MIT (this repo) | Illustrative rules for decision **drafts** |

Also considered, not in v0.1: SEC EDGAR loan agreements (Zenodo; large), CFPB complaints (CC0; different task).

See `data/SOURCES.md`.

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
loanrag stats

# CI-style eval (scripted LLM, no API key)
llmeval run eval/gold.yaml --target loanrag.evaltarget:ask \
  --scorers exact_match citation safety --thresholds eval/thresholds.yaml

# Live answers (your key only)
export ANTHROPIC_API_KEY=...
loanrag ask "What is the interest rate in the August 2023 mortgage contract for the \$500,000 loan?"
loanrag ask "Draft a decision for that file" --decision
loanrag serve   # http://127.0.0.1:8000
```

Rebuild the raw subset from Hugging Face (network): `loanrag fetch --limit 40`.

## What it shows (interview)

- Finance-shaped **document RAG** with hybrid retrieval (hashing + BM25) and citations  
- **Abstention** on out-of-scope questions (AML, foreign law, etc.)  
- **Human-in-the-loop** decision draft — never auto-approves  
- Eval via [llm-eval-harness](https://github.com/mdkarimuddin/llm-eval-harness) in CI  

## Limits

- Synthetic Gretel text (includes synthetic PII strings) — treat as fiction  
- Hashing embedder (laptop/CI); not the published bge-small quality of other demos  
- Tiny gold set; expand before claiming robustness  
- No deploy yet (optional later: Render Free or CSC Rahti)

## Layout

```
data/raw/       committed Gretel subset
data/policy/    demo underwriting policy (synthetic)
src/loanrag/    fetch, chunk, retrieve, answer, API, eval target
eval/           gold + thresholds
```
