import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from database.audit_db import get_audit_summary_metrics, get_audit_logs
from database.review_db import get_review_metrics
from utils.exceptions import render_exception_ui

st.set_page_config(page_title="Executive Dashboard - IntelliRecon", layout="wide", page_icon="📈")

st.title("📈 Executive Analytics Dashboard")
st.caption("Real-time operational metrics, automated decision distribution, vendor statistics, and system health.")

st.divider()

try:
    # 1. Fetch Aggregated Metrics
    metrics = get_audit_summary_metrics()
    rev_metrics = get_review_metrics()

    c1, c2, c3, c4, c5, c6 = st.columns(6)
    c1.metric("Total Invoices", metrics["total_invoices"])
    c2.metric("Approved", metrics["approved"])
    c3.metric("Rejected", metrics["rejected"])
    c4.metric("Pending Review", rev_metrics["pending"])
    c5.metric("Avg Confidence", f"{metrics['avg_confidence']}%")
    c6.metric("Avg Proc Time", f"{metrics['avg_processing_time_ms']} ms")

    st.divider()

    # Fetch logs for charts
    logs = get_audit_logs(limit=1000)

    if not logs:
        st.info("No invoice processing data available yet. Upload invoices on the 'Upload' page to populate analytics.")
    else:
        df = pd.DataFrame(logs)

        # Row 1: Decision Distribution & Validation Status Breakdown
        chart_col1, chart_col2 = st.columns(2)

        with chart_col1:
            st.subheader("🎯 Automated Decision Distribution")
            decision_counts = df['decision'].value_counts().reset_index()
            decision_counts.columns = ['Decision', 'Count']

            fig_donut = px.pie(
                decision_counts,
                names='Decision',
                values='Count',
                hole=0.4,
                color='Decision',
                color_discrete_map={
                    "APPROVED": "#10B981",
                    "REVIEW_REQUIRED": "#F59E0B",
                    "REJECTED": "#EF4444"
                }
            )
            fig_donut.update_layout(margin=dict(t=20, b=20, l=20, r=20), height=320)
            st.plotly_chart(fig_donut, use_container_width=True)

        with chart_col2:
            st.subheader("🔍 Validation Status Breakdown")
            status_counts = df['validation_status'].value_counts().reset_index()
            status_counts.columns = ['Status', 'Count']

            fig_bar = px.bar(
                status_counts,
                x='Status',
                y='Count',
                color='Status',
                color_discrete_sequence=px.colors.qualitative.Set2
            )
            fig_bar.update_layout(margin=dict(t=20, b=20, l=20, r=20), height=320, showlegend=False)
            st.plotly_chart(fig_bar, use_container_width=True)

        st.divider()

        # Row 2: Top Vendors & Confidence Distribution
        chart_col3, chart_col4 = st.columns(2)

        with chart_col3:
            st.subheader("🏢 Top Vendors by Invoice Volume")
            if 'seller' in df.columns:
                df_vendors = df[df['seller'].notna() & (df['seller'] != "")]
                vendor_counts = df_vendors['seller'].value_counts().head(7).reset_index()
                vendor_counts.columns = ['Vendor', 'Invoices']

                fig_vendor = px.bar(
                    vendor_counts,
                    y='Vendor',
                    x='Invoices',
                    orientation='h',
                    color='Invoices',
                    color_continuous_scale='Blues'
                )
                fig_vendor.update_layout(margin=dict(t=20, b=20, l=20, r=20), height=320, yaxis=dict(autorange="reversed"))
                st.plotly_chart(fig_vendor, use_container_width=True)

        with chart_col4:
            st.subheader("📊 Confidence Score Histogram")
            fig_hist = px.histogram(
                df,
                x="confidence",
                nbins=20,
                color="decision",
                color_discrete_map={
                    "APPROVED": "#10B981",
                    "REVIEW_REQUIRED": "#F59E0B",
                    "REJECTED": "#EF4444"
                },
                labels={"confidence": "Weighted Confidence Score (%)"}
            )
            fig_hist.update_layout(margin=dict(t=20, b=20, l=20, r=20), height=320)
            st.plotly_chart(fig_hist, use_container_width=True)

        st.divider()

        # Row 3: Largest Invoices Data Table
        st.subheader("💰 Largest Processed Invoices")
        if 'invoice_amount' in df.columns:
            df_sorted = df.sort_values(by='invoice_amount', ascending=False).head(10)
            display_cols = [
                'id', 'invoice_number', 'seller', 'buyer', 'invoice_amount',
                'matched_po_number', 'validation_status', 'decision', 'confidence'
            ]
            valid_cols = [c for c in display_cols if c in df_sorted.columns]
            st.dataframe(df_sorted[valid_cols], use_container_width=True)

except Exception as exc:
    render_exception_ui(exc, "Executive Dashboard Error")