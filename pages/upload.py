import os
import streamlit as st
import pandas as pd
from utils.file_handler import save_uploaded_file
from services.pipeline import process_single_document, extract_zip_and_process
from models.validator_schema import ValidationStatus, Severity
from models.decision_schema import DecisionStatus
from utils.exceptions import render_exception_ui

st.set_page_config(page_title="Upload & Reconcile Invoices - IntelliRecon", layout="wide", page_icon="📄")

st.title("📄 Invoice Reconciliation System")
st.caption("Upload single invoices, multi-file batches, or ZIP archives for automated AI parsing, PO matching, and decision routing.")

st.divider()

tab_single, tab_batch = st.tabs(["📄 Single Document Upload", "📦 Multi-File & ZIP Batch Upload"])

# -------------------------------------------------------
# TAB 1: Single Invoice Processing
# -------------------------------------------------------
with tab_single:
    uploaded_file = st.file_uploader(
        "Choose an Invoice File (PDF, PNG, JPG, JPEG)",
        type=["pdf", "png", "jpg", "jpeg"],
        key="single_file_uploader"
    )

    if uploaded_file:
        try:
            file_path = save_uploaded_file(uploaded_file)

            col_meta1, col_meta2, col_meta3 = st.columns(3)
            col_meta1.info(f"**File Name:** {uploaded_file.name}")
            col_meta2.info(f"**File Type:** {uploaded_file.type}")
            col_meta3.info(f"**File Size:** {uploaded_file.size / 1024:.2f} KB")

            with st.spinner("Processing invoice through AI pipeline (Parse ➔ Extract ➔ Validate ➔ Decision ➔ Audit Log)..."):
                pipeline_out = process_single_document(file_path, original_filename=uploaded_file.name)

            invoice = pipeline_out["invoice"]
            validation = pipeline_out["validation"]
            decision = pipeline_out["decision"]
            raw_text = pipeline_out["raw_text"]
            processing_time_ms = pipeline_out["processing_time_ms"]

            st.divider()
            st.header("📊 Pipeline Processing Results")

            # Banner Metrics
            m1, m2, m3, m4 = st.columns(4)

            decision_color_map = {
                DecisionStatus.APPROVED: "🟢 APPROVED",
                DecisionStatus.REVIEW_REQUIRED: "🟡 REVIEW REQUIRED",
                DecisionStatus.REJECTED: "🔴 REJECTED"
            }

            m1.metric("Final Decision", decision_color_map.get(decision.decision, decision.decision.value))
            m2.metric("Weighted Confidence", f"{decision.confidence:.1f}%")
            m3.metric("Validation Status", validation.status.value)
            m4.metric("Processing Time", f"{processing_time_ms:.1f} ms")

            st.progress(min(max(float(decision.confidence) / 100.0, 0.0), 1.0))

            if decision.decision == DecisionStatus.APPROVED:
                st.success(f"✅ **Auto-Approved:** {decision.reason}")
            elif decision.decision == DecisionStatus.REVIEW_REQUIRED:
                st.warning(f"⚖️ **Routed to Review Queue:** {decision.reason}")
            else:
                st.error(f"❌ **Rejected:** {decision.reason}")

            st.subheader("📋 Invoice vs Matched Purchase Order")
            col_inv, col_po = st.columns(2)

            with col_inv:
                st.markdown("### 📄 Extracted Invoice Attributes")
                st.write(f"**Seller Name:** {invoice.seller_name or invoice.vendor_name or 'N/A'}")
                st.write(f"**Buyer Name:** {invoice.buyer_name or 'N/A'}")
                st.write(f"**Invoice Number:** {invoice.invoice_number or 'N/A'}")
                st.write(f"**Invoice Date:** {invoice.invoice_date or 'N/A'}")
                st.write(f"**PO Number:** {invoice.po_number or 'N/A'}")
                amount_disp = f"{invoice.amount:.2f}" if invoice.amount is not None else "N/A"
                st.write(f"**Amount:** {amount_disp}")
                st.write(f"**Currency:** {invoice.currency or 'N/A'}")

            with col_po:
                st.markdown("### 🛒 Matched Purchase Order Record")
                st.write(f"**Matched PO Number:** {validation.matched_po_number or 'Not Found / None'}")
                st.write(f"**Matched Seller:** {validation.matched_seller or 'N/A'}")
                st.write(f"**Matched Buyer:** {validation.matched_buyer or 'N/A'}")
                st.write(f"**Recommended Action:** {decision.recommended_action}")

            st.divider()

            # Matched & Mismatch Breakdown Tables
            col_tab1, col_tab2 = st.columns(2)

            with col_tab1:
                st.markdown("### ✅ Matched Fields")
                if validation.matched_fields:
                    matched_data = [
                        {
                            "Field": m.field,
                            "Invoice Value": str(m.invoice_value),
                            "Reference Value": str(m.reference_value)
                        }
                        for m in validation.matched_fields
                    ]
                    st.dataframe(matched_data, use_container_width=True)
                else:
                    st.info("No matching fields found.")

            with col_tab2:
                st.markdown("### 🚨 Field Mismatches & Discrepancies")
                if validation.mismatches:
                    mismatch_data = [
                        {
                            "Field": m.field,
                            "Invoice Value": str(m.invoice_value),
                            "Reference Value": str(m.reference_value),
                            "Severity": m.severity.value if isinstance(m.severity, Severity) else str(m.severity),
                            "Reason": m.reason
                        }
                        for m in validation.mismatches
                    ]
                    st.dataframe(mismatch_data, use_container_width=True)
                else:
                    st.success("No mismatches detected!")

            with st.expander("📄 Raw Document Extracted Text", expanded=False):
                st.text_area("Extracted Text Payload", raw_text, height=200)

        except Exception as exc:
            render_exception_ui(exc, "Single Upload Processing Error")

# -------------------------------------------------------
# TAB 2: Multi-File & ZIP Batch Upload Processing
# -------------------------------------------------------
with tab_batch:
    st.subheader("📦 Batch Invoice Reconciliation")
    st.write("Upload multiple PDFs/Images or a single ZIP archive containing invoices for asynchronous processing.")

    batch_files = st.file_uploader(
        "Upload Multiple Invoice Files or a ZIP Archive",
        type=["pdf", "png", "jpg", "jpeg", "zip"],
        accept_multiple_files=True,
        key="batch_uploader"
    )

    if batch_files:
        if st.button("🚀 Start Batch Processing", type="primary"):
            try:
                all_results = []
                file_paths_to_process = []

                # Handle files
                zip_file_path = None
                for bf in batch_files:
                    fp = save_uploaded_file(bf)
                    if bf.name.lower().endswith(".zip"):
                        zip_file_path = fp
                    else:
                        file_paths_to_process.append(fp)

                progress_bar = st.progress(0.0)
                status_box = st.empty()

                if zip_file_path:
                    status_box.info("Extracting ZIP archive and scanning documents...")
                    all_results = extract_zip_and_process(zip_file_path)
                    progress_bar.progress(1.0)
                else:
                    total = len(file_paths_to_process)
                    for i, fp in enumerate(file_paths_to_process):
                        status_box.info(f"Processing item {i+1} of {total}: {os.path.basename(fp)}...")
                        res = process_single_document(fp)
                        all_results.append(res)
                        progress_bar.progress((i + 1) / total)

                status_box.success(f"Batch processing completed! Processed {len(all_results)} invoices.")

                # Summary Statistics
                approved_cnt = sum(1 for r in all_results if r.get("status") == "SUCCESS" and r.get("decision").decision == DecisionStatus.APPROVED)
                review_cnt = sum(1 for r in all_results if r.get("status") == "SUCCESS" and r.get("decision").decision == DecisionStatus.REVIEW_REQUIRED)
                rejected_cnt = sum(1 for r in all_results if r.get("status") == "SUCCESS" and r.get("decision").decision == DecisionStatus.REJECTED)
                failed_cnt = sum(1 for r in all_results if r.get("status") != "SUCCESS")

                b1, b2, b3, b4, b5 = st.columns(5)
                b1.metric("Total Batch Items", len(all_results))
                b2.metric("Approved", approved_cnt)
                b3.metric("Review Required", review_cnt)
                b4.metric("Rejected", rejected_cnt)
                b5.metric("Processing Failures", failed_cnt)

                st.divider()

                # Detailed Table
                table_rows = []
                for r in all_results:
                    if r.get("status") == "SUCCESS":
                        inv = r["invoice"]
                        dec = r["decision"]
                        val = r["validation"]
                        table_rows.append({
                            "File Name": r["file_name"],
                            "Invoice Number": inv.invoice_number if inv else "N/A",
                            "Seller": (inv.seller_name or inv.vendor_name) if inv else "N/A",
                            "Matched PO": val.matched_po_number or "N/A",
                            "Decision": dec.decision.value,
                            "Confidence (%)": f"{dec.confidence:.1f}%",
                            "Processing Time (ms)": r["processing_time_ms"]
                        })
                    else:
                        table_rows.append({
                            "File Name": r.get("file_name", "Unknown"),
                            "Invoice Number": "ERROR",
                            "Seller": "N/A",
                            "Matched PO": "N/A",
                            "Decision": "FAILED",
                            "Confidence (%)": "0.0%",
                            "Processing Time (ms)": 0.0
                        })

                df_batch = pd.DataFrame(table_rows)
                st.dataframe(df_batch, use_container_width=True)

            except Exception as exc:
                render_exception_ui(exc, "Batch Processing Error")