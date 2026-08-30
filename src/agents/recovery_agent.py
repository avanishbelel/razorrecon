import os
import json
import time
from dotenv import load_dotenv
import google.generativeai as genai
import sys

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

load_dotenv()
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
model = genai.GenerativeModel("gemini-3.1-flash-lite")

RECOVERY_PROMPT = """You are a polite but firm finance-ops assistant for an Indian B2B company. Draft short recovery messages for the following outstanding payments. Keep each message under 60 words, professional, friendly, and include the exact shortfall amount. Do not threaten. Offer a simple next step.

CASES:
{cases_text}

Respond ONLY with a valid JSON array, no markdown:
[
  {{"invoice_id": "INV-XXX", "subject": "short email subject", "message": "the drafted message"}}
]
"""

def draft_recovery_messages(reconciliation_results, invoices_df):
    recoverable = [
        r for r in reconciliation_results
        if r.status == "PARTIAL" or (r.status == "UNMATCHED")
    ]
    if not recoverable:
        return []

    cases_text = ""
    for r in recoverable:
        inv_row = invoices_df[invoices_df["invoice_id"] == r.invoice_id]
        customer = inv_row.iloc[0]["customer_name"] if not inv_row.empty else "Customer"
        shortfall = r.expected_amount - r.matched_amount
        cases_text += f"- {r.invoice_id} | {customer} | Invoice ₹{r.expected_amount} | Received ₹{r.matched_amount} | Shortfall ₹{shortfall} | Reason: {r.status}\n"

    prompt = RECOVERY_PROMPT.format(cases_text=cases_text)

    try:
        response = model.generate_content(prompt, request_options={"timeout": 60})
        text = response.text.strip().replace("```json", "").replace("```", "").strip()
        drafts = json.loads(text)
    except Exception as e:
        print(f"⚠️ Recovery drafting failed: {e}")
        return []

    return drafts


if __name__ == "__main__":
    from src.orchestrator.run_reconciliation import run_pipeline

    results, invoices = run_pipeline()
    drafts = draft_recovery_messages(results, invoices)

    print(f"✅ Drafted {len(drafts)} recovery messages\n")
    for d in drafts[:5]:
        print(f"--- {d['invoice_id']} ---")
        print(f"Subject: {d['subject']}")
        print(f"{d['message']}\n")