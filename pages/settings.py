import os
import streamlit as st
import config
from database.database import get_purchase_order_count, get_all_purchase_orders
from database.audit_db import get_audit_summary_metrics
from database.init_db import initialize_database
from database.init_audit_db import initialize_audit_database
from utils.exceptions import render_exception_ui

st.set_page_config(page_title="Settings & Configurator - IntelliRecon", layout="wide", page_icon="⚙️")

st.title("⚙️ System Settings & Health")
st.caption("Inspect platform configurations, database status, API connections, and system log files.")

st.divider()

try:
    t_sys, t_db, t_logs = st.tabs(["🎛️ System Configuration", "🗄️ Reference DB & Seed", "📜 Live Application Logs"])

    # Tab 1: System Configuration
    with t_sys:
        st.subheader("🔑 API & Model Integration Status")

        api_key_status = "✅ Configured" if config.GROQ_API_KEY else "⚠️ Missing (Running Fallback / Mock Mode)"
        st.info(f"**Groq API Key:** {api_key_status}")
        st.write(f"**Groq Model Target:** `{config.GROQ_MODEL_NAME}`")
        st.write(f"**LLM Temperature:** `{config.GROQ_TEMPERATURE}`")

        st.divider()
        st.subheader("🎯 Decision Thresholds & Scoring Weights")

        c1, c2, c3 = st.columns(3)
        c1.metric("MATCHED Threshold", f"{config.CONFIDENCE_MATCHED_THRESHOLD}%")
        c2.metric("PARTIAL_MATCH Threshold", f"{config.CONFIDENCE_PARTIAL_THRESHOLD}%")
        c3.metric("PO Candidate Min Score", config.CANDIDATE_PO_MIN_SCORE)

        st.markdown("### ⚖️ Weighted Scoring Rules")
        weights_df = [
            {"Attribute": "Seller Name", "Weight": f"{config.WEIGHT_SELLER * 100}%"},
            {"Attribute": "Invoice Amount", "Weight": f"{config.WEIGHT_AMOUNT * 100}%"},
            {"Attribute": "Buyer Name", "Weight": f"{config.WEIGHT_BUYER * 100}%"},
            {"Attribute": "Currency", "Weight": f"{config.WEIGHT_CURRENCY * 100}%"},
            {"Attribute": "Invoice Date", "Weight": f"{config.WEIGHT_DATE * 100}%"}
        ]
        st.dataframe(weights_df, use_container_width=True)

    # Tab 2: Reference Database Status & Management
    with t_db:
        st.subheader("🗄️ Database Records Status")

        po_count = get_purchase_order_count()
        audit_metrics = get_audit_summary_metrics()

        d1, d2, d3 = st.columns(3)
        d1.metric("Purchase Orders in Database", po_count)
        d2.metric("Total Audit Logged Invoices", audit_metrics["total_invoices"])
        d3.metric("Audit Database File Path", str(config.AUDIT_DATABASE_PATH))

        st.divider()
        st.subheader("⚡ Database Maintenance")

        if st.button("🔄 Re-initialize & Seed Reference Purchase Orders DB"):
            initialize_database()
            initialize_audit_database()
            st.success("Database schemas re-initialized and reference Purchase Orders seeded successfully!")
            st.rerun()

        st.markdown("### 🛒 Reference Purchase Orders Preview")
        pos = get_all_purchase_orders()
        if pos:
            st.dataframe(pos, use_container_width=True)

    # Tab 3: Application Logs
    with t_logs:
        st.subheader("📜 Application Log Viewer")

        if os.path.exists(config.LOG_FILE_PATH):
            with open(config.LOG_FILE_PATH, "r", encoding="utf-8") as f:
                log_content = f.read()

            st.text_area("Live Log Output (logs/app.log)", log_content, height=450)

            if st.button("🗑️ Clear Log File"):
                with open(config.LOG_FILE_PATH, "w", encoding="utf-8") as f:
                    f.write("")
                st.success("Log file cleared successfully.")
                st.rerun()
        else:
            st.info("Log file does not exist yet. Run operations to generate logs.")

except Exception as exc:
    render_exception_ui(exc, "Settings Error")