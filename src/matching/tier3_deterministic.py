import pandas as pd
from rapidfuzz import fuzz
import sys, os
from itertools import combinations

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))
from src.core_models import ReconciliationResult


def name_similarity(cust_name, bank_desc):
    clean_name = cust_name.upper().replace(" ", "")
    return fuzz.partial_ratio(clean_name, str(bank_desc).upper())


def tier3_deterministic_match(invoices, bank, matched_invoice_ids, matched_bank_idx):
    remaining_invoices = invoices[~invoices["invoice_id"].isin(matched_invoice_ids)]
    remaining_bank = bank.drop(index=list(matched_bank_idx)).reset_index(drop=True)

    remaining_invoices = remaining_invoices.copy()
    remaining_bank = remaining_bank.copy()
    remaining_invoices["invoice_date"] = pd.to_datetime(remaining_invoices["invoice_date"])
    remaining_bank["txn_date"] = pd.to_datetime(remaining_bank["txn_date"])

    results = []
    used_bank_idx = set()
    resolved_ids = set()

    def candidates_for(inv):
        return [
            (idx, brow) for idx, brow in remaining_bank.iterrows()
            if idx not in used_bank_idx
            and name_similarity(inv["customer_name"], brow["description"]) >= 60
            and 0 <= (brow["txn_date"] - inv["invoice_date"]).days <= 7
        ]

        # --- SPLIT check FIRST: find a SUBSET of credits that sums to invoice amount ---
    for _, inv in remaining_invoices.iterrows():
        candidates = candidates_for(inv)
        found_split = False
        for r in range(2, len(candidates) + 1):
            for combo in combinations(candidates, r):
                amounts_in_combo = [round(b["credit"], 2) for _, b in combo]
                if len(set(amounts_in_combo)) < 2:
                    continue  # skip coincidental equal-amount sums — real splits use unequal parts
                total = sum(amounts_in_combo)
                if abs(total - inv["amount"]) <= inv["amount"] * 0.01:
                    for idx, _ in combo:
                        used_bank_idx.add(idx)
                    resolved_ids.add(inv["invoice_id"])
                    results.append(ReconciliationResult(
                        invoice_id=inv["invoice_id"], status="MATCHED",
                        matched_amount=float(total), expected_amount=float(inv["amount"]),
                        confidence=0.85, tier="TIER3_DETERMINISTIC",
                        explanation=f"Invoice settled across {r} separate bank credits totaling ₹{total}."
                    ))
                    found_split = True
                    break
            if found_split:
                break

    # --- TDS check: single credit ≈ invoice * (1 - x%) ---
    TDS_RATES = [0.01, 0.02, 0.10]
    for _, inv in remaining_invoices.iterrows():
        if inv["invoice_id"] in resolved_ids:
            continue
        for idx, brow in candidates_for(inv):
            for rate in TDS_RATES:
                expected = round(inv["amount"] * (1 - rate), 2)
                if abs(brow["credit"] - expected) <= max(5, expected * 0.005):
                    used_bank_idx.add(idx)
                    resolved_ids.add(inv["invoice_id"])
                    results.append(ReconciliationResult(
                        invoice_id=inv["invoice_id"], status="MATCHED",
                        matched_amount=float(brow["credit"]), expected_amount=float(inv["amount"]),
                        confidence=0.9, tier="TIER3_DETERMINISTIC",
                        explanation=f"Bank credit is {int((1-rate)*100)}% of invoice amount — consistent with {int(rate*100)}% TDS deduction."
                    ))
                    break
            if inv["invoice_id"] in resolved_ids:
                break

    # --- PARTIAL check LAST: single credit is 40-95% of invoice ---
    for _, inv in remaining_invoices.iterrows():
        if inv["invoice_id"] in resolved_ids:
            continue
        for idx, brow in candidates_for(inv):
            pct = brow["credit"] / inv["amount"]
            if 0.4 <= pct <= 0.95:
                used_bank_idx.add(idx)
                resolved_ids.add(inv["invoice_id"])
                shortfall = round(inv["amount"] - brow["credit"], 2)
                results.append(ReconciliationResult(
                    invoice_id=inv["invoice_id"], status="PARTIAL",
                    matched_amount=float(brow["credit"]), expected_amount=float(inv["amount"]),
                    confidence=0.85, tier="TIER3_DETERMINISTIC",
                    explanation=f"Partial payment detected — ₹{shortfall} shortfall. Recovery action needed."
                ))
                break

    for _, inv in remaining_invoices.iterrows():
        if inv["invoice_id"] not in resolved_ids:
            results.append(ReconciliationResult(
                invoice_id=inv["invoice_id"], status="UNMATCHED",
                matched_amount=0.0, expected_amount=float(inv["amount"]),
                confidence=0.0, tier="UNRESOLVED",
                explanation="No matching bank credit found (chargeback, webhook delay, or genuinely unpaid) — flagged for manual review."
            ))

    return results


if __name__ == "__main__":
    from src.matching.tier1_exact import load_data, tier1_exact_match
    from src.matching.tier2_fuzzy import tier2_fuzzy_match

    invoices, settlements, bank = load_data()
    t1, ids1, idx1 = tier1_exact_match(invoices, settlements, bank)
    t2 = tier2_fuzzy_match(invoices, bank, ids1, idx1)
    ids2 = ids1 | {r.invoice_id for r in t2}
    t3 = tier3_deterministic_match(invoices, bank, ids2, idx1)

    matched = [r for r in t3 if r.status in ("MATCHED", "PARTIAL")]
    unresolved = [r for r in t3 if r.status == "UNMATCHED"]
    total = len(t1) + len(t2) + len(matched)

    print(f"\n✅ Tier 1: {len(t1)} | Tier 2: {len(t2)} | Tier 3: {len(matched)} | Unresolved: {len(unresolved)}")
    print(f"   Combined match/resolution rate: {total/len(invoices)*100:.1f}%")

    for r in matched:
        print(f"\n{r.invoice_id}: {r.status} | {r.tier}")
        print(f"   {r.explanation}")