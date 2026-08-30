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
    matched_invoice_ids = set()
    matched_bank_idx = set()

    for _, inv in invoices.iterrows():
        inv_id = inv["invoice_id"]
        settlement_row = settlements[settlements["order_id"] == inv_id]
        if settlement_row.empty:
            continue

        settlement = settlement_row.iloc[0]
        utr = settlement["utr"]
        bank_matches = bank[bank["utr_ref"] == utr]

        if not bank_matches.empty:
            bank_idx = bank_matches.index[0]
            bank_row = bank_matches.iloc[0]

            matched_invoice_ids.add(inv_id)
            matched_bank_idx.add(bank_idx)

            results.append(ReconciliationResult(
                invoice_id=inv_id,
                status="MATCHED",
                matched_amount=float(bank_row["credit"]),
                expected_amount=float(inv["amount"]),
                confidence=0.99,
                tier="TIER1_EXACT",
                explanation=f"UTR {utr} matched exactly between settlement and bank credit."
            ))

    return results, matched_invoice_ids, matched_bank_idx


if __name__ == "__main__":
    invoices, settlements, bank = load_data()
    results, matched_ids, matched_idx = tier1_exact_match(invoices, settlements, bank)
    print(f"✅ Tier 1 Exact Match: {len(results)} invoices matched out of {len(invoices)} total")
    print(f"   Match rate so far: {len(results)/len(invoices)*100:.1f}%")