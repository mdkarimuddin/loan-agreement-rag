# Corpus sources

| Piece | Source | License | Notes |
|---|---|---|---|
| Loan / mortgage / credit synthetic documents (40 files) | [gretelai/synthetic_pii_finance_multilingual](https://huggingface.co/datasets/gretelai/synthetic_pii_finance_multilingual) | Apache-2.0 | English subset filtered to loan/mortgage/credit types. **Synthetic text** with synthetic PII spans — not real customers. |
| Demo credit policy | `data/policy/demo_credit_policy.md` (this repo) | MIT (with the code) | Author-written illustrative rules for decision **drafts** only. |

Fetched for this demo on 30 Nov 2026. Rebuild with `loanrag fetch` (streams Hugging Face; needs network).

**Not included:** SEC EDGAR real filings (available on Zenodo; larger download — optional later), CFPB complaint narratives (CC0; different task — complaint RAG, not agreement terms).
