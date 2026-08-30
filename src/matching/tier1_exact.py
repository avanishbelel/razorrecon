import pandas as pd
import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))
from src.core_models import ReconciliationResult


def load_data():
    invoices = pd.read_csv("data/sample/invoices.csv")
    settlements = pd.read_csv("data/sample/razorpay_settlements.csv")
    bank = pd.read_csv("data/sample/bank_statement.csv")
    return invoices, settlements, bank


def tier1_exact_match(invoices, settlements, bank):
    results = []
    matched_bank_utrs = set()

    for _, inv in invoices.iterrows():
        inv_id = inv["invoice_id"]

        # Step 1: does a settlement exist for this invoice?
        settlement_row = settlements[settlements["order_id"] == inv_id]

        if settlement_row.empty:
            continue  # no settlement — Tier 2/3 or "unpaid" territory, skip for now

        settlement = settlement_row.iloc[0]
        utr = settlement["utr"]

        # Step 2: does that UTR appear in the bank statement?
        bank_row = bank[bank["utr_ref"] == utr]

        if not bank_row.empty:
            matched_bank_utrs.add(utr)
            results.append(ReconciliationResult(
                invoice_id=inv_id,
                status="MATCHED",
                matched_amount=float(bank_row.iloc[0]["credit"]),
                expected_amount=float(inv["amount"]),
                confidence=0.99,
                tier="TIER1_EXACT",
                explanation=f"UTR {utr} matched exactly between settlement and bank credit."
            ))

    return results, matched_bank_utrs


if __name__ == "__main__":
    invoices, settlements, bank = load_data()
    results, matched_utrs = tier1_exact_match(invoices, settlements, bank)

    print(f"✅ Tier 1 Exact Match: {len(results)} invoices matched out of {len(invoices)} total")
    print(f"   Match rate so far: {len(results)/len(invoices)*100:.1f}%")

    # show 3 examples
    for r in results[:3]:
        print(f"\n{r.invoice_id}: {r.status} | expected ₹{r.expected_amount} → got ₹{r.matched_amount:.2f}")
        print(f"   {r.explanation}")