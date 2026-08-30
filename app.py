import streamlit as st
import pandas as pd
import sys, os

sys.path.append(os.path.abspath(os.path.dirname(__file__)))
from src.matching.tier1_exact import tier1_exact_match
from src.matching.tier2_fuzzy import tier2_fuzzy_match
from src.matching.tier3_deterministic import tier3_deterministic_match
from src.agents.recovery_agent import draft_recovery_messages
from src.dashboard.styles import CUSTOM_CSS

st.set_page_config(page_title="RazorRecon | AI Finance Controller", layout="wide", page_icon="💠")
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

# ---------- HERO ----------
st.markdown("""
<div class="rr-hero">
    <h1>💠 RazorRecon</h1>
    <p>Autonomous multi-tier reconciliation & recovery engine — deterministic matching first, AI reasoning only where it earns its place.</p>
</div>
""", unsafe_allow_html=True)

# ---------- FILE UPLOAD ----------
st.markdown('<div class="rr-section-title">📂 Upload your records</div>', unsafe_allow_html=True)
col1, col2, col3 = st.columns(3)
with col1:
    invoices_file = st.file_uploader("Invoices CSV", type="csv", key="inv")
with col2:
    settlements_file = st.file_uploader("Razorpay Settlements CSV", type="csv", key="set")
with col3:
    bank_file = st.file_uploader("Bank Statement CSV", type="csv", key="bank")

use_sample = st.checkbox("Use bundled sample dataset instead (data/sample/)", value=not any([invoices_file, settlements_file, bank_file]))

run = st.button("⚡ Run Reconciliation", use_container_width=False)

if "results" not in st.session_state:
    st.session_state.results = None
    st.session_state.invoices = None
    st.session_state.drafts = None

if run:
    with st.spinner("Running Tier 1 → Tier 2 → Tier 3 pipeline..."):
        try:
            if use_sample:
                invoices = pd.read_csv("data/sample/invoices.csv")
                settlements = pd.read_csv("data/sample/razorpay_settlements.csv")
                bank = pd.read_csv("data/sample/bank_statement.csv")
            else:
                if not (invoices_file and settlements_file and bank_file):
                    st.error("Please upload all 3 files, or check 'Use bundled sample dataset'.")
                    st.stop()
                invoices = pd.read_csv(invoices_file)
                settlements = pd.read_csv(settlements_file)
                bank = pd.read_csv(bank_file)

            t1, ids1, idx1 = tier1_exact_match(invoices, settlements, bank)
            t2, idx2 = tier2_fuzzy_match(invoices, bank, ids1, idx1)
            ids2 = ids1 | {r.invoice_id for r in t2}
            combined_idx = idx1 | idx2
            t3 = tier3_deterministic_match(invoices, bank, ids2, combined_idx)

            all_results = t1 + t2 + t3
            st.session_state.results = all_results
            st.session_state.invoices = invoices

        except Exception as e:
            st.error(f"Pipeline failed: {e}")
            st.stop()

# ---------- RESULTS ----------
if st.session_state.results:
    results = st.session_state.results
    invoices = st.session_state.invoices

    t1_count = sum(1 for r in results if r.tier == "TIER1_EXACT")
    t2_count = sum(1 for r in results if r.tier == "TIER2_FUZZY")
    t3_count = sum(1 for r in results if r.tier == "TIER3_DETERMINISTIC")
    unresolved = sum(1 for r in results if r.status == "UNMATCHED")
    total = len(invoices)
    matched = t1_count + t2_count + t3_count
    recoverable_value = sum((r.expected_amount - r.matched_amount) for r in results if r.status == "PARTIAL")

    st.markdown('<div class="rr-section-title">📊 Reconciliation Summary</div>', unsafe_allow_html=True)
    m1, m2, m3, m4, m5 = st.columns(5)
    for col, label, value, sub in [
        (m1, "Total Invoices", total, ""),
        (m2, "Match Rate", f"{matched/total*100:.1f}%", f"{matched}/{total} resolved"),
        (m3, "Tier 1 · Exact", t1_count, "zero AI"),
        (m4, "Tier 2+3 · Fuzzy/Rules", t2_count + t3_count, "no LLM used"),
        (m5, "Unresolved", unresolved, "flagged for review"),
    ]:
        with col:
            st.markdown(f"""
            <div class="rr-metric-card">
                <div class="rr-metric-label">{label}</div>
                <div class="rr-metric-value">{value}</div>
                <div class="rr-metric-sub">{sub}</div>
            </div>
            """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    tab1, tab2 = st.tabs(["📋 Full Results", "💰 Recovery Center"])

    with tab1:
        badge_map = {
            "TIER1_EXACT": "badge-tier1", "TIER2_FUZZY": "badge-tier2",
            "TIER3_DETERMINISTIC": "badge-tier3", "UNRESOLVED": "badge-unresolved"
        }
        df_display = pd.DataFrame([{
            "Invoice": r.invoice_id, "Status": r.status, "Tier": r.tier,
            "Expected (₹)": r.expected_amount, "Matched (₹)": r.matched_amount,
            "Confidence": f"{r.confidence:.0%}", "Explanation": r.explanation
        } for r in results])
        st.dataframe(df_display, use_container_width=True, height=460)

    with tab2:
        st.markdown(f"""
        <div class="rr-metric-card" style="margin-bottom:20px;">
            <div class="rr-metric-label">Recoverable Value Identified</div>
            <div class="rr-metric-value">₹{recoverable_value:,.0f}</div>
        </div>
        """, unsafe_allow_html=True)

        if st.button("✉️ Draft Recovery Messages with AI"):
            with st.spinner("Gemini is drafting recovery messages..."):
                drafts = draft_recovery_messages(results, invoices)
                st.session_state.drafts = drafts

        if st.session_state.drafts:
            for d in st.session_state.drafts:
                r = next((x for x in results if x.invoice_id == d["invoice_id"]), None)
                shortfall = (r.expected_amount - r.matched_amount) if r else 0
                st.markdown(f"""
                <div class="recovery-card">
                    <h4>{d['invoice_id']} — {d['subject']}</h4>
                    <p class="shortfall">Shortfall: ₹{shortfall:,.0f}</p>
                    <p style="color:#3A4560; font-size:14px;">{d['message']}</p>
                </div>
                """, unsafe_allow_html=True)
                st.button(f"✅ Mark {d['invoice_id']} as Sent", key=f"sent_{d['invoice_id']}")
else:
    st.info("Upload your files (or use the sample dataset) and click **Run Reconciliation** to begin.")