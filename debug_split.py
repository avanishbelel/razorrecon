import pandas as pd
import sys, os

sys.path.append(os.path.abspath(os.path.dirname(__file__)))
from src.matching.tier1_exact import load_data, tier1_exact_match
from src.matching.tier2_fuzzy import tier2_fuzzy_match

invoices, settlements, bank = load_data()

t1, ids1, idx1 = tier1_exact_match(invoices, settlements, bank)
t2, idx2 = tier2_fuzzy_match(invoices, bank, ids1, idx1)

inv = invoices[invoices["invoice_id"] == "INV-063"].iloc[0]
print(f"INV-063: customer='{inv['customer_name']}' amount={inv['amount']} date={inv['invoice_date']}")

name_key = inv["customer_name"].upper().replace(" ", "")[:8]
matches = bank[bank["description"].str.upper().str.contains(name_key, na=False)]
print(f"\nAll bank rows for this customer:")
print(matches[["txn_date", "description", "credit"]].to_string())

print(f"\nBank row indexes used by Tier1: {sorted(idx1) == sorted(idx1)}")
print(f"Was any of this customer's bank row index in Tier1's used set?")
for idx in matches.index:
    print(f"  idx {idx}: used by Tier1={idx in idx1}, used by Tier2={idx in idx2}")

print(f"\nWas INV-063 matched by Tier1? {'INV-063' in ids1}")
print(f"Was INV-063 matched by Tier2? {'INV-063' in [r.invoice_id for r in t2]}")