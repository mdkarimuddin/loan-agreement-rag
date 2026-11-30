"""Load committed raw JSONL + demo policy into Doc objects."""

from __future__ import annotations

import json
import os
from pathlib import Path

from loanrag.schema import Doc


def data_root() -> Path:
    """Resolve data/ whether running from a git checkout or a Docker install."""
    env = os.environ.get("LOANRAG_DATA_ROOT")
    if env:
        return Path(env)
    here = Path(__file__).resolve()
    candidates = [
        Path.cwd() / "data",
        here.parents[2] / "data",  # .../src/loanrag → repo root
        Path("/app/data"),
    ]
    for root in candidates:
        if (root / "raw" / "gretel_loan_docs.jsonl").exists():
            return root
    raise FileNotFoundError(
        "loan corpus not found; set LOANRAG_DATA_ROOT or run from the repo with data/raw/"
    )


def load_docs() -> list[Doc]:
    root = data_root()
    raw = root / "raw" / "gretel_loan_docs.jsonl"
    policy = root / "policy" / "demo_credit_policy.md"
    docs: list[Doc] = []
    for line in raw.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        docs.append(
            Doc(
                id=row["id"],
                title=row.get("expanded_type") or row.get("document_type") or row["id"],
                text=row["text"],
                source=row.get("source", ""),
                doc_type=row.get("document_type", ""),
                meta={"license": row.get("license", "Apache-2.0")},
            )
        )
    if policy.exists():
        docs.append(
            Doc(
                id="demo-credit-policy",
                title="Demo Credit Policy",
                text=policy.read_text(encoding="utf-8"),
                source="local",
                doc_type="policy",
                meta={"license": "MIT", "synthetic": True},
            )
        )
    return docs
