import os
import pandas as pd
import streamlit as st
from datetime import datetime
from agent import amounts_for, build_facts, draft_email, check_draft

st.set_page_config(page_title="Payment Follow-up Agent")
st.title("Payment Follow-up Agent")
st.caption("Stripe reconciliation → AI drafts → AI check → human approval")

recon = pd.read_csv("reconciliation.csv")
exceptions = recon[recon["status"] != "Matched"]
total_at_risk = sum(amounts_for(row)[0] for _, row in exceptions.iterrows())

col1, col2, col3 = st.columns(3)
col1.metric("Invoices checked", len(recon))
col2.metric("Exceptions", len(exceptions))
col3.metric("Amount at risk", f"${total_at_risk:,.2f}")

if "drafts" not in st.session_state:
    st.session_state.drafts = {}
if "decisions" not in st.session_state:
    st.session_state.decisions = {}

if st.button("Generate drafts", type="primary"):
    with st.spinner("Drafting and checking emails..."):
        for _, row in exceptions.iterrows():
            facts = build_facts(row)
            draft = draft_email(facts)
            verdict = check_draft(draft, facts)
            st.session_state.drafts[row["invoice_number"]] = {"draft": draft, "verdict": verdict}


def record(row, decision, final_text, original_text, verdict):
    at_risk, _ = amounts_for(row)
    if decision == "approved":
        os.makedirs("drafts", exist_ok=True)
        with open(f"drafts/{row['invoice_number']}.txt", "w", encoding="utf-8") as f:
            f.write(final_text)
    entry = pd.DataFrame([{
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "invoice_number": row["invoice_number"],
        "client": row["client"],
        "issue": row["status"],
        "amount_at_risk": round(at_risk, 2),
        "decision": decision,
        "checker": verdict,
        "edited_by_human": final_text != original_text,
    }])
    log_file = "action_log.csv"
    entry.to_csv(log_file, mode="a", header=not os.path.exists(log_file), index=False)
    st.session_state.decisions[row["invoice_number"]] = decision


for _, row in exceptions.iterrows():
    inv = row["invoice_number"]
    if inv not in st.session_state.drafts:
        continue
    item = st.session_state.drafts[inv]

    st.divider()
    st.subheader(f"{inv} · {row['client']} · {row['status']}")

    if item["verdict"].startswith("PASS"):
        st.success("Checker: PASS")
    else:
        st.error(f"Checker: {item['verdict']}")

    final_text = st.text_area("Draft (you can edit before approving)", item["draft"], height=280, key=f"text_{inv}")

    if inv in st.session_state.decisions:
        st.info(f"Decision recorded: {st.session_state.decisions[inv]}")
    else:
        approve_col, reject_col = st.columns(2)
        if approve_col.button("✅ Approve", key=f"approve_{inv}"):
            record(row, "approved", final_text, item["draft"], item["verdict"])
            st.rerun()
        if reject_col.button("❌ Reject", key=f"reject_{inv}"):
            record(row, "rejected", final_text, item["draft"], item["verdict"])
            st.rerun()