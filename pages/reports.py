import streamlit as st
from database.audit_db import get_audit_logs
from services.report_generator import generate_csv_report, generate_excel_report, generate_pdf_report
from utils.exceptions import render_exception_ui

st.set_page_config(page_title="Export Reports - IntelliRecon", layout="wide", page_icon="📥")

st.title("📥 Export Executive Reports")
st.caption("Generate and download audit trail, decision, and validation reports in CSV, Excel, and PDF formats.")

st.divider()

try:
    c_decision, c_status, c_limit = st.columns(3)

    with c_decision:
        decision_filter = st.selectbox(
            "Filter Decision",
            options=["ALL", "APPROVED", "REVIEW_REQUIRED", "REJECTED"],
            index=0
        )

    with c_status:
        status_filter = st.selectbox(
            "Filter Validation Status",
            options=["ALL", "MATCHED", "PARTIAL_MATCH", "MAJOR_MISMATCH", "PO_NOT_FOUND", "INVALID_INVOICE"],
            index=0
        )

    with c_limit:
        limit = st.slider("Max Records to Export", min_value=10, max_value=1000, value=500, step=10)

    records = get_audit_logs(
        decision_filter=decision_filter,
        validation_status_filter=status_filter,
        limit=limit
    )

    st.subheader(f"📊 Ready for Export ({len(records)} Records)")

    if not records:
        st.warning("No audit records found matching selected filter criteria.")
    else:
        st.dataframe(records, use_container_width=True)

        st.divider()
        st.subheader("💾 Choose Export Format")

        btn_col1, btn_col2, btn_col3 = st.columns(3)

        # CSV Export
        with btn_col1:
            csv_data = generate_csv_report(records)
            st.download_button(
                label="📄 Download CSV Report",
                data=csv_data,
                file_name="intellirecon_audit_report.csv",
                mime="text/csv",
                use_container_width=True
            )

        # Excel Export
        with btn_col2:
            excel_bytes = generate_excel_report(records)
            st.download_button(
                label="📊 Download Excel (.xlsx) Report",
                data=excel_bytes,
                file_name="intellirecon_audit_report.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True
            )

        # PDF Export
        with btn_col3:
            pdf_bytes = generate_pdf_report(records)
            st.download_button(
                label="📕 Download PDF Report",
                data=pdf_bytes,
                file_name="intellirecon_audit_report.pdf",
                mime="application/pdf",
                use_container_width=True
            )

except Exception as exc:
    render_exception_ui(exc, "Report Generation Error")
