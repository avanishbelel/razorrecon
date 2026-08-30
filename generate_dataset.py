"""
RazorRecon — Synthetic Dataset Generator
Generates: invoices.csv, razorpay_settlements.csv, bank_statement.csv, ground_truth.csv
Every record is tagged in ground_truth so we can measure real accuracy later.
"""

import random
import pandas as pd
from datetime import datetime, timedelta
from faker import Faker

random.seed(42)  # Reproducibility — anyone can re-run and get identical data
fake = Faker("en_IN")
Faker.seed(42)

COMPANIES = [
    "Priya Foods Pvt Ltd", "Sharma Traders", "Nexlite Solutions",
    "GreenKart Organics", "Bharat Textiles", "Kavya Enterprises",
    "Omkar Industries", "TechnoServe India", "Anand Dairy Co",
    "Lakshmi Agencies", "Metro Hardware", "Sunrise Pharma",
]

def mangle_name(name: str) -> str:
    """Simulate how banks butcher names in narrations."""
    n = name.upper().replace("PRIVATE", "P").replace("PVT LTD", "P LTD")
    n = n.replace(" ", "")[:18]
    return n

def make_utr():
    return f"UTR{random.randint(10**11, 10**12 - 1)}"

def rzp_fee(amount):
    fee = round(amount * 0.02, 2)
    gst = round(fee * 0.18, 2)
    return fee, gst

invoices, settlements, bank_rows, truth = [], [], [], []
base_date = datetime(2026, 7, 1)
inv_num = 0

def next_invoice(amount, case, customer=None, status="pending"):
    global inv_num
    inv_num += 1
    inv_id = f"INV-{inv_num:03d}"
    d = base_date + timedelta(days=random.randint(0, 20))
    customer = customer or random.choice(COMPANIES)
    invoices.append({
        "invoice_id": inv_id, "customer_name": customer,
        "amount": amount, "invoice_date": d.date(),
        "due_date": (d + timedelta(days=14)).date(), "status": status,
    })
    return inv_id, customer, d

def add_settlement(inv_id, gross, d, refund=0.0, chargeback=0.0, utr=None):
    fee, gst = rzp_fee(gross)
    net = round(gross - fee - gst - refund - chargeback, 2)
    utr = utr or make_utr()
    pay_id = f"pay_{fake.lexify('??????????').upper()}"
    settlements.append({
        "payment_id": pay_id, "order_id": inv_id, "gross_amount": gross,
        "fee": fee, "gst_on_fee": gst, "refund": refund,
        "chargeback": chargeback, "net_amount": net,
        "settlement_date": (d + timedelta(days=2)).date(), "utr": utr,
        "payment_status": "captured",
    })
    return net, utr, d + timedelta(days=2)

def add_bank(amount, d, desc, utr=""):
    bank_rows.append({
        "txn_date": d.date(), "description": desc,
        "credit": amount, "debit": 0.0, "utr_ref": utr,
    })

def tag(inv_id, case, note):
    truth.append({"invoice_id": inv_id, "case_type": case, "expected_outcome": note})

# ── 60 CLEAN ────────────────────────────────────────────────
for _ in range(60):
    amt = random.choice([2500, 5000, 8400, 12000, 18500, 25000, 42000])
    inv, cust, d = next_invoice(amt, "CLEAN")
    net, utr, sd = add_settlement(inv, amt, d)
    add_bank(net, sd, f"RAZORPAY SETTLEMENT {utr}", utr)
    tag(inv, "CLEAN", "AUTO_MATCH_TIER1")

# ── 6 PARTIAL (direct bank transfer, underpaid) ─────────────
for _ in range(6):
    amt = random.choice([50000, 60000, 75000])
    paid = round(amt * random.choice([0.5, 0.8]), 2)
    inv, cust, d = next_invoice(amt, "PARTIAL")
    add_bank(paid, d + timedelta(days=3), f"NEFT/{mangle_name(cust)}/{make_utr()}")
    tag(inv, "PARTIAL", f"RECOVERY_TRIGGER shortfall={amt - paid}")

# ── 6 TDS (10% deducted at source) ──────────────────────────
for _ in range(6):
    amt = random.choice([30000, 50000, 100000])
    inv, cust, d = next_invoice(amt, "TDS")
    add_bank(round(amt * 0.9, 2), d + timedelta(days=4),
             f"NEFT/{mangle_name(cust)}/TDS/{make_utr()}")
    tag(inv, "TDS", "MATCH_WITH_TDS_EXPLANATION 10pct")

# ── 6 NAME_MISMATCH (direct transfer, mangled narration) ────
for _ in range(6):
    amt = random.choice([7300, 15600, 23800])
    inv, cust, d = next_invoice(amt, "NAME_MISMATCH")
    add_bank(amt, d + timedelta(days=2), f"UPI/{mangle_name(cust)}/{random.randint(10**8,10**9)}")
    tag(inv, "NAME_MISMATCH", "FUZZY_MATCH_TIER2")

# ── 4 REFUND ────────────────────────────────────────────────
for _ in range(4):
    amt = random.choice([9000, 14000])
    inv, cust, d = next_invoice(amt, "REFUND")
    refund = round(amt * 0.5, 2)
    net, utr, sd = add_settlement(inv, amt, d, refund=refund)
    add_bank(net, sd, f"RAZORPAY SETTLEMENT {utr}", utr)
    tag(inv, "REFUND", f"MATCH_WITH_REFUND_EXPLANATION refund={refund}")

# ── 3 CHARGEBACK ────────────────────────────────────────────
for _ in range(3):
    amt = random.choice([11000, 22000])
    inv, cust, d = next_invoice(amt, "CHARGEBACK")
    net, utr, sd = add_settlement(inv, amt, d, chargeback=amt)
    if net > 0:
        add_bank(net, sd, f"RAZORPAY SETTLEMENT {utr}", utr)
    tag(inv, "CHARGEBACK", "EXCEPTION_DISPUTE_FLAG")

# ── 3 DUPLICATE (paid twice) ────────────────────────────────
for _ in range(3):
    amt = random.choice([6000, 9500])
    inv, cust, d = next_invoice(amt, "DUPLICATE")
    for _ in range(2):
        net, utr, sd = add_settlement(inv, amt, d)
        add_bank(net, sd, f"RAZORPAY SETTLEMENT {utr}", utr)
    tag(inv, "DUPLICATE", "RECOVERY_TRIGGER_REFUND_DRAFT")

# ── 3 SPLIT (one invoice, two bank credits) ─────────────────
for _ in range(3):
    amt = 40000
    inv, cust, d = next_invoice(amt, "SPLIT")
    for part, gap in [(25000, 2), (15000, 6)]:
        add_bank(part, d + timedelta(days=gap), f"NEFT/{mangle_name(cust)}/{make_utr()}")
    tag(inv, "SPLIT", "MATCH_MULTI_CREDIT")

# ── 3 WEBHOOK_DELAY (captured, bank credit missing) ─────────
for _ in range(3):
    amt = random.choice([4800, 13200])
    inv, cust, d = next_invoice(amt, "WEBHOOK_DELAY")
    add_settlement(inv, amt, d)  # settlement exists, NO bank row
    tag(inv, "WEBHOOK_DELAY", "PENDING_SETTLEMENT_TPLUS2")

# ── 3 UNPAID (no payment anywhere) ──────────────────────────
for _ in range(3):
    amt = random.choice([35000, 58000])
    inv, cust, d = next_invoice(amt, "UNPAID")
    tag(inv, "UNPAID", "RECOVERY_TRIGGER_REMINDER")

# ── 3 GHOST (bank credit, no invoice at all) ────────────────
for _ in range(3):
    add_bank(random.choice([3333, 7777, 19999]),
             base_date + timedelta(days=random.randint(5, 20)),
             f"IMPS/{fake.first_name().upper()}/{make_utr()}")
    truth.append({"invoice_id": "NONE", "case_type": "GHOST",
                  "expected_outcome": "QUARANTINE_UNKNOWN_CREDIT"})

# ── Shuffle bank statement (real statements aren't ordered by our logic) ──
random.shuffle(bank_rows)

pd.DataFrame(invoices).to_csv("data/sample/invoices.csv", index=False)
pd.DataFrame(settlements).to_csv("data/sample/razorpay_settlements.csv", index=False)
pd.DataFrame(bank_rows).to_csv("data/sample/bank_statement.csv", index=False)
pd.DataFrame(truth).to_csv("data/ground_truth.csv", index=False)

print(f"✅ {len(invoices)} invoices | {len(settlements)} settlements | {len(bank_rows)} bank rows")
print(pd.DataFrame(truth)["case_type"].value_counts())