import streamlit as st
import config
from database.init_db import initialize_database
from database.init_audit_db import initialize_audit_database
from database.audit_db import get_audit_summary_metrics
from database.review_db import get_review_metrics
from utils.exceptions import render_exception_ui

# Page Config
st.set_page_config(
    page_title=config.APP_TITLE,
    page_icon=config.APP_ICON,
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize Databases automatically on app start
try:
    initialize_database()
    initialize_audit_database()
except Exception as err:
    st.error(f"Failed to auto-initialize databases: {err}")

# Custom Enterprise CSS Theme
st.markdown("""
    <style>
        .main-header {
            font-size: 2.5rem;
            font-weight: 800;
            background: linear-gradient(90deg, #3B82F6 0%, #8B5CF6 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin-bottom: 0px;
        }
        .sub-header {
            font-size: 1.1rem;
            color: #94A3B8;
            margin-bottom: 25px;
        }
        .feature-card {
            background-color: #1E293B;
            padding: 20px;
            border-radius: 12px;
            border: 1px solid #334155;
            height: 100%;
        }
    </style>
""", unsafe_allow_html=True)

# Main Banner
st.markdown('<div class="main-header">⚡ IntelliRecon</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-header">Enterprise AI-Powered Invoice Reconciliation & Automated Decision Platform</div>', unsafe_allow_html=True)

st.divider()

try:
    # Summary System Banner
    audit_metrics = get_audit_summary_metrics()
    review_metrics = get_review_metrics()

    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("Total Invoices", audit_metrics["total_invoices"])
    col2.metric("Auto-Approved", audit_metrics["approved"])
    col3.metric("Pending Review", review_metrics["pending"])
    col4.metric("Rejected", audit_metrics["rejected"])
    col5.metric("Avg Confidence", f"{audit_metrics['avg_confidence']}%")

    st.divider()

    st.subheader("🎯 Enterprise Navigation Modules")

    nav1, nav2, nav3 = st.columns(3)

    with nav1:
        st.markdown("""
            <div class="feature-card">
                <h3>📄 Upload & Reconcile</h3>
                <p>Upload single PDF/Image invoices or ZIP archives for AI extraction, PO fuzzy matching, weighted scoring, and decision routing.</p>
            </div>
        """, unsafe_allow_html=True)
        if st.button("Go to Invoice Upload ➔", key="nav_upload", use_container_width=True):
            st.switch_page("pages/upload.py")

    with nav2:
        st.markdown("""
            <div class="feature-card">
                <h3>⚖️ Human Review Queue</h3>
                <p>Verify partial matches, audit discrepancies, add reviewer commentary, and approve, reject, or escalate invoices.</p>
            </div>
        """, unsafe_allow_html=True)
        if st.button("Go to Review Queue ➔", key="nav_review", use_container_width=True):
            st.switch_page("pages/review_queue.py")

    with nav3:
        st.markdown("""
            <div class="feature-card">
                <h3>📈 Executive Dashboard</h3>
                <p>Interactive Plotly analytics, decision distribution donuts, vendor breakdowns, and confidence histograms.</p>
            </div>
        """, unsafe_allow_html=True)
        if st.button("Go to Executive Dashboard ➔", key="nav_dashboard", use_container_width=True):
            st.switch_page("pages/dashboard.py")

    st.markdown("<br>", unsafe_allow_html=True)

    nav4, nav5, nav6 = st.columns(3)

    with nav4:
        st.markdown("""
            <div class="feature-card">
                <h3>🔎 Global Search</h3>
                <p>Filter and inspect historical audit logs by invoice number, purchase order, vendor, date, status, or amount.</p>
            </div>
        """, unsafe_allow_html=True)
        if st.button("Go to Global Search ➔", key="nav_search", use_container_width=True):
            st.switch_page("pages/search.py")

    with nav5:
        st.markdown("""
            <div class="feature-card">
                <h3>📥 Export Reports</h3>
                <p>Export audit logs and reconciliation decision records in executive CSV, Excel (.xlsx), and formatted PDF reports.</p>
            </div>
        """, unsafe_allow_html=True)
        if st.button("Go to Export Reports ➔", key="nav_reports", use_container_width=True):
            st.switch_page("pages/reports.py")

    with nav6:
        st.markdown("""
            <div class="feature-card">
                <h3>⚙️ Settings & System Health</h3>
                <p>Inspect API connections, confidence thresholds, reference PO database records, and application log output.</p>
            </div>
        """, unsafe_allow_html=True)
        if st.button("Go to System Settings ➔", key="nav_settings", use_container_width=True):
            st.switch_page("pages/settings.py")

    st.divider()

    # System Pipeline Architecture Overview
    st.subheader("🏗️ Production AI Pipeline Architecture")
    st.markdown("""
    ```
    [ Document Upload / ZIP ] ──► [ PDF Parser / OCR Engine ]
                                            │
                                            ▼
    [ Decision Result ] ◄── [ Validator Agent ] ◄── [ Groq Extractor Agent ]
             │                       │
             ▼                       ▼
    [ Audit Logger DB ]     [ PO Database & Candidate Scoring ]
             │
      (REVIEW_REQUIRED)
             │
             ▼
    [ Human Review Queue ] ──► [ Executive Dashboard & Export Reports ]
    ```
    """)

except Exception as exc:
    render_exception_ui(exc, "Application Landing Page Error")

# Sidebar Branding
st.sidebar.title("⚡ IntelliRecon")
st.sidebar.caption("Enterprise AI Platform v2.5")
st.sidebar.markdown("---")
st.sidebar.info("💡 **Tip:** Use the sidebar or navigation cards above to move between platform modules.")