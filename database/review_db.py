"""
Database DAO for managing the Human Review Queue.
"""

from typing import Optional, List, Dict, Any
from database.init_audit_db import get_audit_db_connection, initialize_audit_database
from models.schemas import InvoiceSchema
from models.validator_schema import ValidationResult
from models.decision_schema import DecisionResult
from utils.exceptions import DatabaseException
from utils.logger import logger


def add_to_review_queue(
    audit_id: int,
    invoice: Optional[InvoiceSchema],
    validation: ValidationResult,
    decision: DecisionResult
) -> int:
    """
    Insert a pending item into the Human Review Queue.

    Args:
        audit_id (int): Associated audit log ID.
        invoice (Optional[InvoiceSchema]): Invoice extracted data.
        validation (ValidationResult): Validation result.
        decision (DecisionResult): Decision agent output.

    Returns:
        int: Created review_id.
    """
    try:
        initialize_audit_database()
        conn = get_audit_db_connection()
        cursor = conn.cursor()

        inv_num = invoice.invoice_number if invoice else None
        seller = (invoice.seller_name or invoice.vendor_name) if invoice else None
        buyer = invoice.buyer_name if invoice else None
        amount = invoice.amount if invoice else None
        matched_po = validation.matched_po_number
        confidence = decision.confidence

        cursor.execute(
            """
            INSERT INTO review_queue (
                audit_id, invoice_number, seller, buyer, amount, matched_po,
                confidence, status, comments
            ) VALUES (?, ?, ?, ?, ?, ?, ?, 'PENDING', ?)
            """,
            (
                audit_id, inv_num, seller, buyer, amount, matched_po,
                confidence, f"Automated decision rule: {decision.reason}"
            )
        )

        review_id = cursor.lastrowid
        conn.commit()
        conn.close()

        logger.info(f"Invoice #{inv_num or 'N/A'} added to Human Review Queue (Review ID #{review_id}).")
        return review_id

    except Exception as exc:
        logger.error(f"Failed to add item to review queue: {exc}")
        raise DatabaseException(f"Failed to insert record into review queue: {str(exc)}")


def get_review_queue(
    status_filter: Optional[str] = "PENDING",
    search_query: Optional[str] = None,
    limit: int = 50,
    offset: int = 0
) -> List[Dict[str, Any]]:
    """
    Fetch review queue items with optional status filtering and search query.
    """
    try:
        initialize_audit_database()
        conn = get_audit_db_connection()
        cursor = conn.cursor()

        sql = """
            SELECT rq.*, al.matched_fields_json, al.mismatches_json, al.file_name, al.raw_text, al.validation_status
            FROM review_queue rq
            LEFT JOIN audit_logs al ON rq.audit_id = al.id
            WHERE 1=1
        """
        params = []

        if status_filter and status_filter.upper() != "ALL":
            sql += " AND rq.status = ?"
            params.append(status_filter.upper())

        if search_query and search_query.strip():
            q = f"%{search_query.strip()}%"
            sql += """ AND (
                LOWER(rq.invoice_number) LIKE LOWER(?) OR
                LOWER(rq.seller) LIKE LOWER(?) OR
                LOWER(rq.buyer) LIKE LOWER(?) OR
                LOWER(rq.matched_po) LIKE LOWER(?) OR
                LOWER(rq.reviewer) LIKE LOWER(?)
            )"""
            params.extend([q, q, q, q, q])

        sql += " ORDER BY rq.review_id DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        cursor.execute(sql, params)
        rows = cursor.fetchall()
        conn.close()

        return [dict(r) for r in rows]

    except Exception as exc:
        logger.error(f"Error querying review queue: {exc}")
        return []


def update_review_action(
    review_id: int,
    action_status: str,
    reviewer_name: str,
    comments: str
) -> bool:
    """
    Update a review queue item with decision (APPROVED, REJECTED, ESCALATED), reviewer, and comments.

    Args:
        review_id (int): ID of review queue entry.
        action_status (str): APPROVED, REJECTED, or ESCALATED.
        reviewer_name (str): Identity of the user/reviewer.
        comments (str): Review comments.

    Returns:
        bool: True if successfully updated.
    """
    try:
        conn = get_audit_db_connection()
        cursor = conn.cursor()

        cursor.execute(
            """
            UPDATE review_queue
            SET status = ?,
                reviewer = ?,
                comments = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE review_id = ?
            """,
            (action_status.upper(), reviewer_name, comments, review_id)
        )

        # Optionally update audit log decision status as well
        cursor.execute(
            "SELECT audit_id FROM review_queue WHERE review_id = ?",
            (review_id,)
        )
        row = cursor.fetchone()
        if row and row["audit_id"]:
            new_audit_decision = action_status.upper()
            cursor.execute(
                "UPDATE audit_logs SET decision = ? WHERE id = ?",
                (new_audit_decision, row["audit_id"])
            )

        conn.commit()
        conn.close()

        logger.info(f"Review #{review_id} updated to {action_status} by {reviewer_name}.")
        return True

    except Exception as exc:
        logger.error(f"Failed to update review action: {exc}")
        raise DatabaseException(f"Error updating review queue record #{review_id}: {str(exc)}")


def get_review_metrics() -> Dict[str, int]:
    """
    Return breakdown counts of review queue statuses.
    """
    try:
        initialize_audit_database()
        conn = get_audit_db_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) FROM review_queue WHERE status = 'PENDING'")
        pending = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM review_queue WHERE status = 'APPROVED'")
        approved = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM review_queue WHERE status = 'REJECTED'")
        rejected = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM review_queue WHERE status = 'ESCALATED'")
        escalated = cursor.fetchone()[0]

        conn.close()

        return {
            "pending": pending,
            "approved": approved,
            "rejected": rejected,
            "escalated": escalated,
            "total": pending + approved + rejected + escalated
        }
    except Exception as exc:
        logger.error(f"Error fetching review metrics: {exc}")
        return {"pending": 0, "approved": 0, "rejected": 0, "escalated": 0, "total": 0}
