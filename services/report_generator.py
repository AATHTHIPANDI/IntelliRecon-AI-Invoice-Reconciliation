"""
Report Generator Service for exporting IntelliRecon audit data to CSV, Excel, and PDF formats.
"""

import io
import csv
import pandas as pd
from typing import List, Dict, Any
from utils.logger import logger


def generate_csv_report(audit_records: List[Dict[str, Any]]) -> str:
    """
    Generate CSV string from audit records.
    """
    output = io.StringIO()
    writer = csv.writer(output)

    # Header
    writer.writerow([
        "Audit ID", "Timestamp", "Invoice Number", "Invoice Date", "Seller", "Buyer",
        "Invoice Amount", "Matched PO Number", "Validation Status", "Decision",
        "Confidence (%)", "Processing Time (ms)", "File Name"
    ])

    for rec in audit_records:
        writer.writerow([
            rec.get("id", ""),
            rec.get("timestamp", ""),
            rec.get("invoice_number", ""),
            rec.get("invoice_date", ""),
            rec.get("seller", ""),
            rec.get("buyer", ""),
            rec.get("invoice_amount", ""),
            rec.get("matched_po_number", ""),
            rec.get("validation_status", ""),
            rec.get("decision", ""),
            rec.get("confidence", ""),
            rec.get("processing_time_ms", ""),
            rec.get("file_name", "")
        ])

    return output.getvalue()


def generate_excel_report(audit_records: List[Dict[str, Any]]) -> bytes:
    """
    Generate Excel (.xlsx) file bytes from audit records.
    """
    df = pd.DataFrame(audit_records)

    # Select and rename relevant columns for business export
    column_mapping = {
        "id": "Audit ID",
        "timestamp": "Timestamp",
        "invoice_number": "Invoice Number",
        "invoice_date": "Invoice Date",
        "seller": "Seller Name",
        "buyer": "Buyer Name",
        "invoice_amount": "Amount",
        "matched_po_number": "Matched PO",
        "validation_status": "Validation Status",
        "decision": "Decision",
        "confidence": "Confidence (%)",
        "processing_time_ms": "Processing Time (ms)",
        "file_name": "File Name"
    }

    # Filter columns present in DataFrame
    cols_to_use = [c for c in column_mapping.keys() if c in df.columns]
    df_export = df[cols_to_use].rename(columns=column_mapping)

    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df_export.to_excel(writer, index=False, sheet_name="Audit Summary")

    return output.getvalue()


def generate_pdf_report(audit_records: List[Dict[str, Any]]) -> bytes:
    """
    Generate PDF audit summary report using ReportLab or fallback plain formatted PDF.
    """
    try:
        from reportlab.lib.pagesizes import letter, landscape
        from reportlab.lib import colors
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=landscape(letter),
            rightMargin=30, leftMargin=30, topMargin=30, bottomMargin=30
        )
        elements = []
        styles = getSampleStyleSheet()

        title_style = ParagraphStyle(
            'TitleStyle',
            parent=styles['Heading1'],
            fontSize=18,
            textColor=colors.HexColor('#1E293B'),
            spaceAfter=12
        )

        elements.append(Paragraph("<b>IntelliRecon - Executive Audit & Reconciliation Report</b>", title_style))
        elements.append(Paragraph(f"Total Audit Records Exported: {len(audit_records)}", styles['Normal']))
        elements.append(Spacer(1, 15))

        table_data = [[
            "ID", "Timestamp", "Invoice #", "Seller", "Buyer", "Amount",
            "Matched PO", "Status", "Decision", "Conf (%)"
        ]]

        for r in audit_records[:100]:  # Cap at 100 for PDF layout speed
            table_data.append([
                str(r.get("id", "")),
                str(r.get("timestamp", ""))[:10],
                str(r.get("invoice_number", "") or "N/A"),
                str(r.get("seller", "") or "N/A")[:15],
                str(r.get("buyer", "") or "N/A")[:15],
                f"{r.get('invoice_amount', 0.0):.2f}" if r.get('invoice_amount') else "N/A",
                str(r.get("matched_po_number", "") or "N/A"),
                str(r.get("validation_status", "")),
                str(r.get("decision", "")),
                f"{r.get('confidence', 0.0):.1f}%"
            ])

        t = Table(table_data, repeatRows=1)
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0F172A')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 9),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 6),
            ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#F8FAFC')),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#CBD5E1')),
            ('FONTSIZE', (0, 1), (-1, -1), 8),
        ]))

        elements.append(t)
        doc.build(elements)
        buffer.seek(0)
        return buffer.getvalue()

    except Exception as exc:
        logger.warning(f"ReportLab PDF generation fallback triggered due to: {exc}")
        # Fallback text format if ReportLab is not available
        content = "INTELLIRECON EXPORT REPORT\n" + "=" * 50 + "\n\n"
        for r in audit_records:
            content += f"ID: {r.get('id')} | Invoice: {r.get('invoice_number')} | PO: {r.get('matched_po_number')} | Status: {r.get('validation_status')} | Decision: {r.get('decision')} | Confidence: {r.get('confidence')}%\n"
        return content.encode('utf-8')
