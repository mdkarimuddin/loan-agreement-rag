# Deploy on Render (loan underwriter-assist demo)

**Repo:** https://github.com/mdkarimuddin/loan-agreement-rag  
**Live:** https://loan-agreement-rag.onrender.com (Free Web Service, Docker) — live 30 Nov 2026.  
**Rahti:** overkill for this hashing+SQLite demo; use later for ST/vLLM.

## Memory

Render Free = **512MB**. This image uses the hashing embedder and does **not** install sentence-transformers. Corpus is the committed Gretel subset under `data/raw/`.

## Local Docker gate (do this first)

```bash
cd github_repos/loan-agreement-rag
docker build -t loan-agreement-rag .
docker run --rm -p 8000:8000 -e ANTHROPIC_API_KEY -e PORT=8000 loan-agreement-rag
# other terminal:
curl -s http://127.0.0.1:8000/health
curl -s -X POST http://127.0.0.1:8000/ask \
  -H 'Content-Type: application/json' \
  -d '{"question":"What is the interest rate in the August 2023 mortgage contract for the $500,000 loan?","with_decision":true}'
```

## Render click path

1. Push `main` (Dockerfile + this doc).
2. https://dashboard.render.com → **New** → **Web Service**.
3. Connect GitHub → **mdkarimuddin/loan-agreement-rag**, branch `main`.
4. Runtime: **Docker**. Region: EU if offered (e.g. Frankfurt). Instance: **Free**.
5. Health check path: `/health`.
6. Environment → add secret `ANTHROPIC_API_KEY` = your `sk-ant-...`.
7. Deploy. First build installs deps from GitHub (llm-eval-harness) — a few minutes.
8. From phone: `https://<service>.onrender.com/` and `/health`, then one `/ask`.
9. Only then put the live URL in the README.

## Ops notes

- Free tier spins down after idle; first hit can take ~50s.
- `/ask` has **no auth** — keep Anthropic spend limit low (~€5). Prefer sharing with invitees, not LinkedIn broadcast.
- Decision queue is **ephemeral** (`/tmp/loanrag-decisions.db`); redeploy clears pending proposals.
- Human Confirm/Reject stays in the UI; the model only proposes.

## After it is Live

Update README status row with the URL, then invite one outside user (same feedback template idea as eu-regulation-rag).
