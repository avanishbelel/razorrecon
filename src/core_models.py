from pydantic import BaseModel
from typing import Optional, Literal


class Invoice(BaseModel):
    invoice_id: str
    customer_name: str
    amount: float
    invoice_date: str
    due_date: str
    status: str


class Settlement(BaseModel):
    payment_id: str
    order_id: str
    gross_amount: float
    fee: float
    gst_on_fee: float
    refund: float
    chargeback: float
    net_amount: float
    settlement_date: str
    utr: str
    payment_status: str


class BankEntry(BaseModel):
    txn_date: str
    description: str
    credit: float
    debit: float
    utr_ref: str


class ReconciliationResult(BaseModel):
    invoice_id: str
    status: Literal["MATCHED", "PARTIAL", "UNMATCHED", "GHOST"]
    matched_amount: float
    expected_amount: float
    confidence: float
    tier: Literal["TIER1_EXACT", "TIER2_FUZZY", "TIER3_LLM", "TIER3_DETERMINISTIC", "UNRESOLVED"]
    explanation: str