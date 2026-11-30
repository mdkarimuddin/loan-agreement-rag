from __future__ import annotations

import argparse
import json
import os


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="loanrag")
    sub = p.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fetch", help="download English loan subset from Hugging Face Gretel dataset")
    f.add_argument("--limit", type=int, default=40)
    sub.add_parser("stats", help="show corpus stats")
    a = sub.add_parser("ask", help="ask a question (needs ANTHROPIC_API_KEY)")
    a.add_argument("question")
    a.add_argument("--decision", action="store_true", help="also draft a pending human decision")
    s = sub.add_parser("serve", help="run FastAPI on :8000")
    s.add_argument("--port", type=int, default=8000)
    args = p.parse_args(argv)

    if args.cmd == "fetch":
        from loanrag.fetch import fetch

        path = fetch(args.limit)
        print(f"wrote {path}")
        return
    if args.cmd == "stats":
        from loanrag.corpus import load_docs

        docs = load_docs()
        print(f"docs={len(docs)}")
        for d in docs[:5]:
            print(f"  {d.id} ({d.doc_type}) chars={len(d.text)}")
        return
    if args.cmd == "ask":
        from loanrag.llm import AnthropicLLM
        from loanrag.pipeline import Pipeline

        key = os.environ.get("ANTHROPIC_API_KEY", "")
        if not key.startswith("sk-ant-"):
            raise SystemExit("set a real ANTHROPIC_API_KEY in your shell")
        pipe = Pipeline.from_corpus(AnthropicLLM())
        ans = pipe.ask(args.question, with_decision=args.decision)
        print(ans.answer)
        print(f"\ncited={ans.cited} sources={ans.sources[:5]} latency_ms={ans.latency_ms:.0f}")
        if ans.decision_draft:
            print(json.dumps(ans.decision_draft, indent=2))
        return
    if args.cmd == "serve":
        import uvicorn

        from loanrag.api import create_app
        from loanrag.llm import AnthropicLLM
        from loanrag.pipeline import Pipeline

        pipe = Pipeline.from_corpus(AnthropicLLM() if os.environ.get("ANTHROPIC_API_KEY") else None)
        uvicorn.run(create_app(lambda: pipe), host="0.0.0.0", port=args.port)


if __name__ == "__main__":
    main()
