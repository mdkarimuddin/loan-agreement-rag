"""Load committed raw JSONL + demo policy into Doc objects."""

from __future__ import annotations

import json
from pathlib import Path

from loanrag.schema import Doc

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw" / "gretel_loan_docs.jsonl"
POLICY = ROOT / "data" / "policy" / "demo_credit_policy.md"


def load_docs() -> list[Doc]:
    if not RAW.exists():
        raise FileNotFoundError(f"missing {RAW}; run loanrag fetch first")
    docs: list[Doc] = []
    for line in RAW.read_text(encoding="utf-8").splitlines():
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
    if POLICY.exists():
        docs.append(
            Doc(
                id="demo-credit-policy",
                title="Demo Credit Policy",
                text=POLICY.read_text(encoding="utf-8"),
                source="local",
                doc_type="policy",
                meta={"license": "MIT", "synthetic": True},
            )
        )
    return docs
