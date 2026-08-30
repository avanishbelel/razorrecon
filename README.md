# 💠 RazorRecon — Autonomous Multi-Tier Reconciliation & Recovery Engine

Built for the Razorpay AI Buildathon 2026 — Track 4: AI Finance Controller

## The Problem
Indian SMBs juggling UPI, gateway settlements, and bank transfers can't reliably answer
"did this invoice get paid, and if not, why?" — payment status, gateway fees/GST/TDS,
and bank credit timing all live in different systems that don't talk to each other.
Finance teams end up manually cross-checking spreadsheets every month.

## What RazorRecon Does
Given three files — invoices, Razorpay settlement reports, and a bank statement —
RazorRecon reconciles them automatically, explains every rupee gap (fees, GST, TDS,
partial payments, split settlements), and drafts recovery messages for anything
still outstanding, with a human approving before anything is sent.

## Architecture: Three Tiers, Only One Uses AI

| Tier | Method | What it catches | Why |
|------|--------|------------------|-----|
| **Tier 1** | Exact UTR match | Clean settlements | Deterministic — zero hallucination risk on money |
| **Tier 2** | Fuzzy name match (RapidFuzz) + date window | Mangled bank narrations, direct transfers | Algorithmic, explainable |
| **Tier 3** | Rule-based math (TDS %, partial-payment ratio, split-sum combinations) | TDS deductions, partial payments, multi-part settlements | Still deterministic — arithmetic, not reasoning |
| **Recovery Agent** | Gemini (LLM) | Drafts human-readable recovery emails | The one place judgment genuinely beats a template |

**Key design decision:** I initially tried using an LLM to *detect* matches in Tier 3
(see `src/matching/tier3_llm.py`, kept in the repo). It worked — but it once
mislabeled a 20%-shortfall partial payment as a "20% TDS deduction," when my dataset's
TDS rate is fixed at 10%. That's a confidently wrong explanation in a financial audit
trail — worse than an honest "unresolved." I moved detection to deterministic rules
and reserved the LLM for recovery-message drafting, where wrong wording costs nothing
but wrong numbers could cost real money.

## Results (on 97-invoice synthetic dataset, verified against ground truth)
- **100% reconciliation accuracy** against a labeled ground truth (`data/ground_truth.csv`)
- Tier 1: 67 matches (69%) — zero AI
- Tier 2: 6 matches (6%) — fuzzy logic, zero AI
- Tier 3: 15 matches (15%) — rule-based math, zero AI
- 9 invoices correctly quarantined (chargebacks, webhook delays, genuinely unpaid) — not guessed at
- **90.7% auto-resolution rate, 0% AI hallucination risk in the matching layer**

## Failure Recovery (found via actual debugging, not staged)
1. Gemini model deprecations mid-build (`gemini-2.0-flash` → `2.5-flash-lite` → rate
   limits) — solved by moving detection off the LLM entirely (see above).
2. A same-customer, overlapping-date-window bug caused one partial payment to be
   misattributed to an unrelated split invoice. Diagnosed via targeted debug scripts
   (`debug_split.py`, kept in repo), fixed by tightening the match window from 20 days
   to 7 — matching the actual settlement patterns in the data.

## Tech Stack
Python, Pandas, Pydantic, RapidFuzz, Google Gemini API, Streamlit

## Setup
\`\`\`bash
pip install -r requirements.txt
python generate_dataset.py          # generates synthetic data + ground truth
python -m src.orchestrator.run_reconciliation   # CLI run + accuracy check
streamlit run app.py                # full dashboard
\`\`\`

## What I'd Build Next
- Ghost-payment detection (unclaimed bank credits) — logic exists, not yet surfaced in dashboard
- Multi-source reconciliation beyond Razorpay (Paytm, PhonePe direct settlements)
- Persistent storage (currently in-memory per session)