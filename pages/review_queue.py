import json
import streamlit as st
from database.review_db import get_review_queue, update_review_action, get_review_metrics
from utils.exceptions import render_exception_ui
from config import APP_TITLE

st.set_page_config(page_title="Human Review Queue - IntelliRecon", layout="wide", page_icon="⚖️")

# Custom CSS styling
st.markdown("""
    <style>
        .review-card {
            background-color: #1E293B;
            border-radius: 10px;
            padding: 20px;
            margin-bottom: 20px;
            border: 1px solid #334155;
        }
        .badge-pending { background-color: #F59E0B; color: black; padding: 4px 10px; border-radius: 12px; font-weight: bold; }
        .badge-approved { background-color: #10B981; color: white; padding: 4px 10px; border-radius: 12px; font-weight: bold; }
        .badge-rejected { background-color: #EF4444; color: white; padding: 4px 10px; border-radius: 12px; font-weight: bold; }
        .badge-escalated { background-color: #6366F1; color: white; padding: 4px 10px; border-radius: 12px; font-weight: bold; }
    </style>
""", unsafe_allow_html=True)

st.title("⚖️ Human Review Queue")
st.caption("Review, verify, and take action on invoices requiring manual intervention.")

st.divider()

try:
    # Top Level Metrics
    metrics = get_review_metrics()
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Pending Verification", metrics["pending"], delta=None)
    c2.metric("Manually Approved", metrics["approved"])
    c3.metric("Manually Rejected", metrics["rejected"])
    c4.metric("Escalated", metrics["escalated"])
    c5.metric("Total Items", metrics["total"])

    st.divider()

    # Search & Filter Controls
    col_search, col_status = st.columns([3, 1])

    with col_search:
        search_query = st.text_input("🔍 Search Pending Reviews (Invoice #, Seller, Buyer, PO)", "")

    with col_status:
        status_filter = st.selectbox(
            "Filter Status",
            options=["PENDING", "APPROVED", "REJECTED", "ESCALATED", "ALL"],
            index=0
        )

    reviews = get_review_queue(status_filter=status_filter, search_query=search_query, limit=100)

    if not reviews:
        st.info(f"No review items found matching status '{status_filter}' and search query '{search_query}'.")
    else:
        st.subheader(f"📋 Items List ({len(reviews)})")

        for item in reviews:
            rev_id = item["review_id"]
            inv_num = item["invoice_number"] or "Unknown Invoice"
            seller = item["seller"] or "N/A"
            buyer = item["buyer"] or "N/A"
            amount = item["amount"]
            matched_po = item["matched_po"] or "N/A"
            confidence = item["confidence"] or 0.0
            status = item["status"]
            comments = item["comments"] or ""

            # Select expander title badge
            expander_title = f"Review #{rev_id} | Invoice: {inv_num} | Seller: {seller} | PO: {matched_po} | Status: [{status}]"

            with st.expander(expander_title, expanded=(status == "PENDING")):
                m_col1, m_col2, m_col3, m_col4 = st.columns(4)
                m_col1.metric("Invoice Number", inv_num)
                m_col2.metric("Matched PO", matched_po)
                m_col3.metric("Confidence Score", f"{confidence:.1f}%")
                m_col4.metric("Invoice Amount", f"{amount:.2f}" if amount else "N/A")

                st.progress(min(max(float(confidence) / 100.0, 0.0), 1.0))

                # Display Mismatches & Audit Details if available
                mismatches_json = item.get("mismatches_json")
                if mismatches_json:
                    try:
                        mismatches = json.loads(mismatches_json)
                        if mismatches:
                            st.warning("⚠️ **Detected Discrepancies & Mismatches:**")
                            st.dataframe(mismatches, use_container_width=True)
                    except Exception:
                        pass

                matched_json = item.get("matched_fields_json")
                if matched_json:
                    try:
                        matched_fields = json.loads(matched_json)
                        if matched_fields:
                            with st.expander("✅ View Matched Fields", expanded=False):
                                st.dataframe(matched_fields, use_container_width=True)
                    except Exception:
                        pass

                raw_text = item.get("raw_text")
                if raw_text:
                    with st.expander("📄 Raw Extracted Document Text", expanded=False):
                        st.text_area(f"Raw Text #{rev_id}", raw_text, height=150)

                st.markdown("---")
                st.markdown("### ✍️ Reviewer Action Panel")

                form_key = f"review_form_{rev_id}"
                with st.form(form_key):
                    r_col1, r_col2 = st.columns([1, 2])
                    with r_col1:
                        reviewer_input = st.text_input("Reviewer Name", value="Senior Auditor")
                    with r_col2:
                        comment_input = st.text_area("Audit Comments / Reason", value=comments, height=70)

                    btn_col1, btn_col2, btn_col3 = st.columns(3)
                    with btn_col1:
                        approve_submit = st.form_submit_button("🟢 Approve Invoice", use_container_width=True)
                    with btn_col2:
                        reject_submit = st.form_submit_button("🔴 Reject Invoice", use_container_width=True)
                    with btn_col3:
                        escalate_submit = st.form_submit_button("🟡 Escalate Issue", use_container_width=True)

                    if approve_submit:
                        update_review_action(rev_id, "APPROVED", reviewer_input, comment_input)
                        st.success(f"Review #{rev_id} APPROVED successfully!")
                        st.rerun()

                    if reject_submit:
                        update_review_action(rev_id, "REJECTED", reviewer_input, comment_input)
                        st.error(f"Review #{rev_id} REJECTED.")
                        st.rerun()

                    if escalate_submit:
                        update_review_action(rev_id, "ESCALATED", reviewer_input, comment_input)
                        st.warning(f"Review #{rev_id} ESCALATED.")
                        st.rerun()

except Exception as exc:
    render_exception_ui(exc, "Review Queue Error")