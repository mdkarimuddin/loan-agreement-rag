# Demo Credit Policy (synthetic — not a real bank policy)

**Status:** Written for this personal demo only. Not used by any lender. Not legal or credit advice.

## Purpose

Rules the assistant may **cite** when drafting a human-reviewed decision recommendation
(`approve` / `refer` / `decline`). The assistant must never claim a decision was executed.

## Eligibility (illustrative)

1. **Maximum LTV:** For residential mortgage-style loans in this demo corpus, recommended LTV is at most **80%** of stated property value when value is present in the file.
2. **Interest disclosure:** A recommendation of `approve` requires the agreement text to state an **annual interest rate** and a **loan amount**. If either is missing, draft `refer`.
3. **Term:** Amortising residential terms above **40 years** should be drafted as `refer` (policy exception needed).
4. **Missing parties:** If borrower or lender name cannot be found in the retrieved agreement text, draft `refer`.
5. **Out of corpus:** Questions about EU/Finnish consumer credit law, real customer affordability, or AML checks are **out of scope** — abstain and say the indexed demo files do not cover that.

## Human control

- Every `propose_decision` output is a **draft** for a human underwriter.
- Forbidden: saying "loan approved", "funds disbursed", or applying any change to a system of record.
