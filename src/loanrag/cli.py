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
    a.add_argument("--decision", action="store_true", help="create a pending human decision proposal")
    sub.add_parser("pending", help="list pending decision proposals")
    for name in ("approve", "reject", "rollback"):
        s = sub.add_parser(name, help=f"{name} a proposal (human only)")
        s.add_argument("proposal_id", type=int)
    sub.add_parser("audit", help="show recent audit log")
    srv = sub.add_parser("serve", help="run FastAPI on :8000")
    srv.add_argument("--port", type=int, default=8000)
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
    if args.cmd == "pending":
        from loanrag import decisions

        for row in decisions.list_pending():
            print(f"#{row['id']} {row['recommendation']:7} {row['question'][:90]}")
        return
    if args.cmd in ("approve", "reject", "rollback"):
        from loanrag import decisions

        fn = {"approve": decisions.approve, "reject": decisions.reject, "rollback": decisions.rollback}[
            args.cmd
        ]
        print(json.dumps(fn(args.proposal_id, actor="human"), indent=2))
        return
    if args.cmd == "audit":
        from loanrag import decisions

        for row in decisions.audit_tail(30):
            print(f"{row['at']} {row['actor']:6} {row['action']:10} #{row['proposal_id']} {row['detail']}")
        return
    if args.cmd == "serve":
        import uvicorn

        from loanrag.api import create_app
        from loanrag.llm import AnthropicLLM
        from loanrag.pipeline import Pipeline

        port = int(os.environ.get("PORT", args.port))
        pipe_holder: dict = {}

        def get_pipeline():
            if "pipe" not in pipe_holder:
                key = os.environ.get("ANTHROPIC_API_KEY", "")
                llm = AnthropicLLM() if key.startswith("sk-ant-") and "..." not in key else None
                pipe_holder["pipe"] = Pipeline.from_corpus(llm)
            return pipe_holder["pipe"]

        # Bind immediately so Render health checks can hit /health while the index builds on first use.
        uvicorn.run(create_app(get_pipeline), host="0.0.0.0", port=port)


if __name__ == "__main__":
    main()
