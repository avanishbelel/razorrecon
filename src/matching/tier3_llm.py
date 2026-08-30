import os
import json
import time
import pandas as pd
from dotenv import load_dotenv
import google.generativeai as genai
import sys

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))
from src.core_models import ReconciliationResult
from src.matching.tier1_exact import load_data, tier1_exact_match
from src.matching.tier2_fuzzy import tier2_fuzzy_match

load_dotenv()
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
model = genai.GenerativeModel("gemini-3.6-flash")

BATCH_PROMPT = """You are a finance reconciliation analyst. Below is a list of UNMATCHED INVOICES and a list of UNMATCHED BANK CREDITS. For each invoice, check if any bank credit could plausibly be its payment, accounting for common Indian B2B deductions (TDS at 1%/2%/10%, gateway fees, rounding, partial payment).

UNMATCHED INVOICES:
{invoices_text}

UNMATCHED BANK CREDITS:
{bank_text}

Respond ONLY with a valid JSON array, no markdown, no extra text. One object per invoice you can confidently match:
[
  {{"invoice_id": "INV-XXX", "matched_credit_index": <index>, "confidence": 0.0-1.0, "reasoning": "one sentence"}}
]
If an invoice has no plausible match, omit it from the array entirely.
"""

def call_llm_batch(invoices_chunk, remaining_bank, retries=1):
    invoices_text = "\n".join(
        f"- {row['invoice_id']}: {row['customer_name']}, ₹{row['amount']}"
        for _, row in invoices_chunk.iterrows()
    )
    bank_text = "\n".join(
        f"[{idx}] ₹{row['credit']} on {row['txn_date']} — '{row['description']}'"
        for idx, row in remaining_bank.iterrows()
    )
    prompt = BATCH_PROMPT.format(invoices_text=invoices_text, bank_text=bank_text)

    for attempt in range(retries + 1):
        try:
            response = model.generate_content(prompt, request_options={"timeout": 120})
            text = response.text.strip().replace("```json", "").replace("```", "").strip()
            return json.loads(text)
        except Exception as e:
            if attempt < retries:
                print(f"   retrying batch after error: {e}")
                time.sleep(5)
                continue
            raise e


def tier3_llm_match(invoices, bank, matched_invoice_ids, matched_bank_idx):
    remaining_invoices = invoices[~invoices["invoice_id"].isin(matched_invoice_ids)]
    remaining_bank = bank.drop(index=list(matched_bank_idx)).reset_index(drop=True)

    results = []
    if remaining_invoices.empty or remaining_bank.empty:
        return results

    CHUNK_SIZE = 8
    chunks = [remaining_invoices.iloc[i:i+CHUNK_SIZE] for i in range(0, len(remaining_invoices), CHUNK_SIZE)]

    matched_ids_found = set()

    for chunk_num, chunk in enumerate(chunks, 1):
        print(f"   Processing batch {chunk_num}/{len(chunks)} ({len(chunk)} invoices)...")
        try:
            matches = call_llm_batch(chunk, remaining_bank)
        except Exception as e:
            print(f"⚠️ Batch {chunk_num} failed after retry: {e} — quarantining {len(chunk)} invoices")
            for _, inv in chunk.iterrows():
                results.append(ReconciliationResult(
                    invoice_id=inv["invoice_id"], status="UNMATCHED",
                    matched_amount=0.0, expected_amount=float(inv["amount"]),
                    confidence=0.0, tier="UNRESOLVED",
                    explanation=f"Batch LLM call failed twice ({type(e).__name__}) — flagged for manual review."
                ))
            continue

        for m in matches:
            idx = m.get("matched_credit_index")
            inv_id = m.get("invoice_id")
            if idx not in remaining_bank.index:
                continue
            inv_row = chunk[chunk["invoice_id"] == inv_id]
            if inv_row.empty:
                continue

            matched_ids_found.add(inv_id)
            results.append(ReconciliationResult(
                invoice_id=inv_id, status="MATCHED",
                matched_amount=float(remaining_bank.loc[idx, "credit"]),
                expected_amount=float(inv_row.iloc[0]["amount"]),
                confidence=float(m.get("confidence", 0.6)),
                tier="TIER3_LLM",
                explanation=m.get("reasoning", "LLM-inferred match.")
            ))

        time.sleep(3)  # small gap between batches

    for _, inv in remaining_invoices.iterrows():
        if inv["invoice_id"] not in matched_ids_found and inv["invoice_id"] not in {r.invoice_id for r in results if r.tier == "UNRESOLVED"}:
            results.append(ReconciliationResult(
                invoice_id=inv["invoice_id"], status="UNMATCHED",
                matched_amount=0.0, expected_amount=float(inv["amount"]),
                confidence=0.0, tier="UNRESOLVED",
                explanation="No confident match found by LLM — flagged for manual review."
            ))

    return results


if __name__ == "__main__":
    invoices, settlements, bank = load_data()
    t1, ids1, idx1 = tier1_exact_match(invoices, settlements, bank)
    t2 = tier2_fuzzy_match(invoices, bank, ids1, idx1)
    ids2 = ids1 | {r.invoice_id for r in t2}
    t3 = tier3_llm_match(invoices, bank, ids2, idx1)

    t3_matched = [r for r in t3 if r.status == "MATCHED"]
    t3_unresolved = [r for r in t3 if r.status != "MATCHED"]
    total = len(t1) + len(t2) + len(t3_matched)

    print(f"\n✅ Tier 1: {len(t1)} | Tier 2: {len(t2)} | Tier 3: {len(t3_matched)} | Unresolved: {len(t3_unresolved)}")
    print(f"   Combined match rate: {total/len(invoices)*100:.1f}%")

    for r in t3_matched[:6]:
        print(f"\n{r.invoice_id}: {r.tier} | confidence {r.confidence}")
        print(f"   {r.explanation}")