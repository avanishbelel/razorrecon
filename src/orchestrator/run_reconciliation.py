import pandas as pd
import sys, os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))
from src.matching.tier1_exact import load_data, tier1_exact_match
from src.matching.tier2_fuzzy import tier2_fuzzy_match
from src.matching.tier3_deterministic import tier3_deterministic_match


def run_pipeline():
    invoices, settlements, bank = load_data()

    t1, ids1, idx1 = tier1_exact_match(invoices, settlements, bank)
    t2, idx2 = tier2_fuzzy_match(invoices, bank, ids1, idx1)
    ids2 = ids1 | {r.invoice_id for r in t2}
    combined_bank_idx = idx1 | idx2
    t3 = tier3_deterministic_match(invoices, bank, ids2, combined_bank_idx)

    all_results = t1 + t2 + t3
    return all_results, invoices


def check_against_ground_truth(results, invoices):
    truth = pd.read_csv("data/ground_truth.csv")
    truth = truth[truth["invoice_id"] != "NONE"]  # skip ghost rows for now

    results_by_id = {r.invoice_id: r for r in results}

    correct, wrong = 0, []
    for _, row in truth.iterrows():
        inv_id, case = row["invoice_id"], row["case_type"]
        r = results_by_id.get(inv_id)

        if r is None:
            wrong.append((inv_id, case, "NOT_PROCESSED", "-"))
            continue

        # what outcome do we EXPECT for each case type?
        expected_ok = {
            "CLEAN": r.status == "MATCHED",
            "REFUND": r.status == "MATCHED",
            "DUPLICATE": r.status == "MATCHED",
            "NAME_MISMATCH": r.status == "MATCHED",
            "TDS": r.status == "MATCHED",
            "PARTIAL": r.status == "PARTIAL",
            "SPLIT": r.status == "MATCHED" and r.tier == "TIER3_DETERMINISTIC",
            "CHARGEBACK": r.status == "UNMATCHED",
            "WEBHOOK_DELAY": r.status == "UNMATCHED",
            "UNPAID": r.status == "UNMATCHED",
        }.get(case, None)

        if expected_ok:
            correct += 1
        else:
            wrong.append((inv_id, case, r.status, r.explanation))

    total = len(truth)
    print(f"\n📊 GROUND TRUTH CHECK: {correct}/{total} correct ({correct/total*100:.1f}%)")

    if wrong:
        print(f"\n⚠️ {len(wrong)} mismatches:")
        for inv_id, case, got_status, explanation in wrong:
            print(f"   {inv_id} [{case}] → got status='{got_status}' | {explanation}")


if __name__ == "__main__":
    results, invoices = run_pipeline()
    matched = [r for r in results if r.status in ("MATCHED", "PARTIAL")]
    unresolved = [r for r in results if r.status == "UNMATCHED"]

    print(f"✅ Total processed: {len(results)}/{len(invoices)}")
    print(f"   Matched/Partial: {len(matched)} | Unresolved: {len(unresolved)}")
    print(f"   Overall rate: {len(matched)/len(invoices)*100:.1f}%")

    check_against_ground_truth(results, invoices)