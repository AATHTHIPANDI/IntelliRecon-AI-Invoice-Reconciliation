"""
Audit Database DAO for recording immutable invoice processing decisions and execution metrics.
"""

import json
from typing import Optional, List, Dict, Any
from database.init_audit_db import get_audit_db_connection, initialize_audit_database
from models.schemas import InvoiceSchema
from models.validator_schema import ValidationResult
from models.decision_schema import DecisionResult
from utils.exceptions import DatabaseException
from utils.logger import logger


def save_audit_record(
    invoice: Optional[InvoiceSchema],
    validation: ValidationResult,
    decision: DecisionResult,
    processing_time_ms: float = 0.0,
    file_name: str = "Unknown",
    raw_text: str = ""
) -> int:
    """
    Persist an immutable audit record into audit_logs database table.

    Args:
        invoice (Optional[InvoiceSchema]): Extracted invoice details.
        validation (ValidationResult): Validation output.
        decision (DecisionResult): Decision agent output.
        processing_time_ms (float): Processing time in milliseconds.
        file_name (str): Original uploaded file name.
        raw_text (str): Raw extracted document text.

    Returns:
        int: Inserted audit record ID.
    """
    try:
        initialize_audit_database()
        conn = get_audit_db_connection()
        cursor = conn.cursor()

        inv_num = invoice.invoice_number if invoice else None
        seller = (invoice.seller_name or invoice.vendor_name) if invoice else None
        buyer = invoice.buyer_name if invoice else None
        amount = invoice.amount if invoice else None
        inv_date = invoice.invoice_date if invoice else None

        matched_fields_json = json.dumps([m.model_dump() for m in validation.matched_fields])
        mismatches_json = json.dumps([m.model_dump() for m in validation.mismatches])

        cursor.execute(
            """
            INSERT INTO audit_logs (
                invoice_number, seller, buyer, invoice_amount, invoice_date,
                matched_po_number, validation_status, decision, confidence,
                matched_fields_json, mismatches_json, processing_time_ms,
                file_name, raw_text
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                inv_num, seller, buyer, amount, inv_date,
                validation.matched_po_number,
                validation.status.value,
                decision.decision.value,
                decision.confidence,
                matched_fields_json,
                mismatches_json,
                processing_time_ms,
                file_name,
                raw_text
            )
        )

        audit_id = cursor.lastrowid
        conn.commit()
        conn.close()

        logger.info(f"Audit log record successfully saved with ID #{audit_id} for Invoice: {inv_num or 'N/A'}")
        return audit_id

    except Exception as exc:
        logger.error(f"Failed to save audit record: {exc}")
        raise DatabaseException(f"Failed to save audit record to database: {str(exc)}")


def get_audit_logs(
    search_query: Optional[str] = None,
    decision_filter: Optional[str] = None,
    validation_status_filter: Optional[str] = None,
    limit: int = 100,
    offset: int = 0
) -> List[Dict[str, Any]]:
    """
    Query historical audit logs with filtering and pagination.
    """
    try:
        initialize_audit_database()
        conn = get_audit_db_connection()
        cursor = conn.cursor()

        sql = "SELECT * FROM audit_logs WHERE 1=1"
        params = []

        if search_query and search_query.strip():
            q = f"%{search_query.strip()}%"
            sql += """ AND (
                LOWER(invoice_number) LIKE LOWER(?) OR
                LOWER(seller) LIKE LOWER(?) OR
                LOWER(buyer) LIKE LOWER(?) OR
                LOWER(matched_po_number) LIKE LOWER(?) OR
                LOWER(file_name) LIKE LOWER(?)
            )"""
            params.extend([q, q, q, q, q])

        if decision_filter and decision_filter.upper() != "ALL":
            sql += " AND decision = ?"
            params.append(decision_filter.upper())

        if validation_status_filter and validation_status_filter.upper() != "ALL":
            sql += " AND validation_status = ?"
            params.append(validation_status_filter.upper())

        sql += " ORDER BY id DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        cursor.execute(sql, params)
        rows = cursor.fetchall()
        conn.close()

        return [dict(r) for r in rows]

    except Exception as exc:
        logger.error(f"Error querying audit logs: {exc}")
        return []


def get_audit_log_by_id(audit_id: int) -> Optional[Dict[str, Any]]:
    """
    Fetch single audit log record by ID.
    """
    try:
        conn = get_audit_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM audit_logs WHERE id = ?", (audit_id,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None
    except Exception as exc:
        logger.error(f"Error fetching audit log #{audit_id}: {exc}")
        return None


def get_audit_summary_metrics() -> Dict[str, Any]:
    """
    Get aggregated system statistics for Executive Dashboard.
    """
    try:
        initialize_audit_database()
        conn = get_audit_db_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) FROM audit_logs")
        total_invoices = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM audit_logs WHERE decision = 'APPROVED'")
        approved_count = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM audit_logs WHERE decision = 'REJECTED'")
        rejected_count = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM audit_logs WHERE decision = 'REVIEW_REQUIRED'")
        review_required_count = cursor.fetchone()[0]

        cursor.execute("SELECT AVG(confidence) FROM audit_logs")
        avg_confidence = cursor.fetchone()[0] or 0.0

        cursor.execute("SELECT AVG(processing_time_ms) FROM audit_logs")
        avg_processing_time = cursor.fetchone()[0] or 0.0

        conn.close()

        return {
            "total_invoices": total_invoices,
            "approved": approved_count,
            "rejected": rejected_count,
            "review_required": review_required_count,
            "avg_confidence": round(avg_confidence, 2),
            "avg_processing_time_ms": round(avg_processing_time, 2)
        }
    except Exception as exc:
        logger.error(f"Error getting audit metrics: {exc}")
        return {
            "total_invoices": 0, "approved": 0, "rejected": 0,
            "review_required": 0, "avg_confidence": 0.0, "avg_processing_time_ms": 0.0
        }
