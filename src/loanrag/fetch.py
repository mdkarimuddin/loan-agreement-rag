"""Stream a small English loan/mortgage/credit subset from Gretel (Apache-2.0)."""

from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path


def _out() -> Path:
    root = Path(os.environ.get("LOANRAG_DATA_ROOT", Path.cwd() / "data"))
    return root / "raw" / "gretel_loan_docs.jsonl"

WANT = (
    "Loan Agreement",
    "Real Estate Loan Agreement",
    "Mortgage Contract",
    "Loan Application",
    "Credit Application",
    "Credit Card Application",
    "Credit Card Statement",
    "Promissory Note",
)


def fetch(limit: int = 40) -> Path:
    try:
        from datasets import load_dataset
    except ImportError as exc:
        raise RuntimeError("pip install datasets  # only needed for fetch") from exc

    ds = load_dataset("gretelai/synthetic_pii_finance_multilingual", split="train", streaming=True)
    kept: list[dict] = []
    counts: dict[str, int] = {}
    for row in ds:
        lang = (row.get("language") or "").lower()
        if "english" not in lang:
            continue
        dtype = row.get("document_type") or ""
        if dtype not in WANT and not any(x in dtype for x in ("Loan", "Mortgage", "Credit", "Promissory")):
            continue
        text = (row.get("generated_text") or "").strip()
        if len(text) < 800:
            continue
        counts[dtype] = counts.get(dtype, 0) + 1
        if counts[dtype] > 8:
            continue
        idx = row.get("index", len(kept))
        doc_id = f"gretel-{dtype.lower().replace(' ', '-')}-{idx}"
        doc_id = re.sub(r"[^a-z0-9\-]+", "-", doc_id)[:80]
        kept.append(
            {
                "id": doc_id,
                "document_type": dtype,
                "expanded_type": row.get("expanded_type"),
                "language": row.get("language"),
                "source": "gretelai/synthetic_pii_finance_multilingual",
                "license": "Apache-2.0",
                "text": text,
                "sha256": hashlib.sha256(text.encode()).hexdigest()[:16],
            }
        )
        if len(kept) >= limit:
            break
    out = _out()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(json.dumps(d, ensure_ascii=False) for d in kept) + "\n", encoding="utf-8")
    return out
