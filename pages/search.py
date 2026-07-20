import json
import streamlit as st
import pandas as pd
from database.audit_db import get_audit_logs, get_audit_log_by_id
from utils.exceptions import render_exception_ui

st.set_page_config(page_title="Global Search - IntelliRecon", layout="wide", page_icon="🔎")

st.title("🔎 Global Search & Audit Explorer")
st.caption("Perform partial-string and multi-field queries across all processed invoices, PO matches, and decisions.")

st.divider()

try:
    # Filter controls
    f_col1, f_col2, f_col3 = st.columns([3, 1, 1])

    with f_col1:
        query = st.text_input("🔍 Search Query (Invoice #, PO #, Seller, Buyer, File Name)", "")

    with f_col2:
        decision_filter = st.selectbox(
            "Decision",
            options=["ALL", "APPROVED", "REVIEW_REQUIRED", "REJECTED"],
            index=0
        )

    with f_col3:
        status_filter = st.selectbox(
            "Validation Status",
            options=["ALL", "MATCHED", "PARTIAL_MATCH", "MAJOR_MISMATCH", "PO_NOT_FOUND", "INVALID_INVOICE"],
            index=0
        )

    records = get_audit_logs(
        search_query=query,
        decision_filter=decision_filter,
        validation_status_filter=status_filter,
        limit=200
    )

    st.subheader(f"📊 Search Results ({len(records)} records found)")

    if not records:
        st.info("No matching records found. Try adjusting your search query or clear filters.")
    else:
        df = pd.DataFrame(records)

        # Select friendly columns to display in data table
        display_columns = [
            "id", "timestamp", "invoice_number", "seller", "buyer",
            "invoice_amount", "matched_po_number", "validation_status",
            "decision", "confidence", "processing_time_ms", "file_name"
        ]
        available_cols = [c for c in display_columns if c in df.columns]

        st.dataframe(df[available_cols], use_container_width=True)

        st.divider()
        st.subheader("🔍 Audit Record Inspector")

        selected_id = st.number_input(
            "Enter Audit Record ID to inspect full payload:",
            min_value=1,
            max_value=int(df["id"].max()) if not df.empty else 100,
            value=int(df["id"].iloc[0]) if not df.empty else 1,
            step=1
        )

        record = get_audit_log_by_id(selected_id)
        if record:
            st.success(f"Audit Record #{selected_id} details loaded.")

            meta_c1, meta_c2, meta_c3, meta_c4 = st.columns(4)
            meta_c1.metric("Invoice #", record.get("invoice_number") or "N/A")
            meta_c2.metric("Matched PO", record.get("matched_po_number") or "N/A")
            meta_c3.metric("Decision", record.get("decision"))
            meta_c4.metric("Confidence", f"{record.get('confidence')}%")

            t1, t2, t3 = st.tabs(["📋 Field Breakdown", "📄 Extracted Text", "⚙️ Raw Audit Payload"])

            with t1:
                col_m, col_dm = st.columns(2)
                with col_m:
                    st.markdown("### ✅ Matched Fields")
                    m_json = record.get("matched_fields_json")
                    if m_json:
                        try:
                            st.dataframe(json.loads(m_json), use_container_width=True)
                        except Exception:
                            st.write(m_json)
                    else:
                        st.info("No matched fields.")

                with col_dm:
                    st.markdown("### 🚨 Discrepancies & Mismatches")
                    dm_json = record.get("mismatches_json")
                    if dm_json:
                        try:
                            st.dataframe(json.loads(dm_json), use_container_width=True)
                        except Exception:
                            st.write(dm_json)
                    else:
                        st.success("No mismatches.")

            with t2:
                st.text_area("Raw Text Content", record.get("raw_text") or "No text stored.", height=250)

            with t3:
                st.json(record)
        else:
            st.warning(f"No audit record found with ID #{selected_id}.")

except Exception as exc:
    render_exception_ui(exc, "Search Error")
