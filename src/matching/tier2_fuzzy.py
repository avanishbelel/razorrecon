import pandas as pd
from rapidfuzz import fuzz
import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))
from src.core_models import ReconciliationResult
from src.matching.tier1_exact import load_data, tier1_exact_match


def tier2_fuzzy_match(invoices, bank, matched_invoice_ids, matched_bank_idx, threshold=80):
    remaining_invoices = invoices[~invoices["invoice_id"].isin(matched_invoice_ids)].copy()
    remaining_bank = bank.drop(index=list(matched_bank_idx)).copy()

    remaining_invoices["invoice_date"] = pd.to_datetime(remaining_invoices["invoice_date"])
    remaining_bank["txn_date"] = pd.to_datetime(remaining_bank["txn_date"])

    results = []
    used_bank_idx = set()

    for _, inv in remaining_invoices.iterrows():
        best_score, best_idx = 0, None

        for idx, brow in remaining_bank.iterrows():
            if idx in used_bank_idx:
                continue

            days_gap = (brow["txn_date"] - inv["invoice_date"]).days
            if not (0 <= days_gap <= 10):  # tight window: fuzzy-matched clean payments settle fast
                continue

            name_clean = inv["customer_name"].upper().replace(" ", "")
            desc_clean = str(brow["description"]).upper()
            score = fuzz.partial_ratio(name_clean, desc_clean)

            amt_diff_pct = abs(brow["credit"] - inv["amount"]) / inv["amount"] * 100

            if score > best_score and amt_diff_pct <= 5:
                best_score, best_idx = score, idx

        if best_idx is not None and best_score >= threshold:
            brow = remaining_bank.loc[best_idx]
            used_bank_idx.add(best_idx)
            results.append(ReconciliationResult(
                invoice_id=inv["invoice_id"],
                status="MATCHED",
                matched_amount=float(brow["credit"]),
                expected_amount=float(inv["amount"]),
                confidence=round(best_score / 100, 2),
                tier="TIER2_FUZZY",
                explanation=f"Name similarity {best_score}% against bank narration '{brow['description']}'."
            ))

    return results, used_bank_idx


if __name__ == "__main__":
    invoices, settlements, bank = load_data()
    t1_results, matched_ids, matched_idx = tier1_exact_match(invoices, settlements, bank)
    t2_results, t2_bank_idx = tier2_fuzzy_match(invoices, bank, matched_ids, matched_idx)

    total_matched = len(t1_results) + len(t2_results)
    print(f"✅ Tier 1: {len(t1_results)} | Tier 2: {len(t2_results)} | Combined: {total_matched}/{len(invoices)}")