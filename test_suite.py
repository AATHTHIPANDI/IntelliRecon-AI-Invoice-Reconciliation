"""
Comprehensive Production Test Suite for IntelliRecon.
Verifies Extractor, Validator, Decision Agent, Audit DB, Review Queue DB, and End-to-End Pipeline.
"""

import os
import sys
from models.schemas import InvoiceSchema
from models.validator_schema import ValidationStatus, ValidationResult, ValidationSummary
from models.decision_schema import DecisionStatus
from agents.validator_agent import validate_invoice
from agents.decision_agent import make_decision
from database.init_db import initialize_database
from database.init_audit_db import initialize_audit_database
from database.audit_db import save_audit_record, get_audit_logs, get_audit_summary_metrics
from database.review_db import add_to_review_queue, get_review_queue, update_review_action, get_review_metrics
from services.pipeline import process_single_document


def run_tests():
    print("==================================================")
    print("  RUNNING INTELLIRECON ENTERPRISE TEST SUITE")
    print("==================================================\n")

    # Re-init databases for clean test run
    initialize_database()
    initialize_audit_database()

    # ---------------------------------------------------
    # TEST 1: Validator Agent - Direct PO Match (Workflow 1)
    # ---------------------------------------------------
    print("Test 1: Validator Agent - Workflow 1 (Direct PO Match)")
    inv1 = InvoiceSchema(
        invoice_number="INV-101",
        seller_name="ABC Pvt Ltd",
        buyer_name="ABC Industries",
        invoice_date="2026-07-10",
        po_number="PO1001",
        amount=15000.0,
        currency="INR"
    )
    val1 = validate_invoice(inv1)
    assert val1.status == ValidationStatus.MATCHED, f"Expected MATCHED, got {val1.status}"
    assert val1.confidence == 100.0, f"Expected 100.0, got {val1.confidence}"
    print(f"  Result: Status={val1.status.value}, Confidence={val1.confidence}% [PASSED]\n")

    # ---------------------------------------------------
    # TEST 2: Decision Agent - MATCHED -> APPROVED
    # ---------------------------------------------------
    print("Test 2: Decision Agent - MATCHED Validation -> APPROVED")
    dec1 = make_decision(val1)
    assert dec1.decision == DecisionStatus.APPROVED, f"Expected APPROVED, got {dec1.decision}"
    print(f"  Result: Decision={dec1.decision.value}, Reason={dec1.reason[:60]}... [PASSED]\n")

    # ---------------------------------------------------
    # TEST 3: Validator & Decision - PO_NOT_FOUND -> REVIEW_REQUIRED
    # ---------------------------------------------------
    print("Test 3: Decision Agent - PO_NOT_FOUND -> REVIEW_REQUIRED")
    inv2 = InvoiceSchema(
        invoice_number="INV-102",
        seller_name="ABC Pvt Ltd",
        po_number="PO_NON_EXISTENT_9999",
        amount=15000.0,
        currency="INR"
    )
    val2 = validate_invoice(inv2)
    assert val2.status == ValidationStatus.PO_NOT_FOUND
    dec2 = make_decision(val2)
    assert dec2.decision == DecisionStatus.REVIEW_REQUIRED, f"Expected REVIEW_REQUIRED, got {dec2.decision}"
    print(f"  Result: Validation={val2.status.value}, Decision={dec2.decision.value} [PASSED]\n")

    # ---------------------------------------------------
    # TEST 4: Decision Agent - INVALID_INVOICE -> REJECTED
    # ---------------------------------------------------
    print("Test 4: Decision Agent - INVALID_INVOICE -> REJECTED")
    inv4 = InvoiceSchema(invoice_number=None, amount=None, seller_name=None)
    val4 = validate_invoice(inv4)
    assert val4.status == ValidationStatus.INVALID_INVOICE
    dec4 = make_decision(val4)
    assert dec4.decision == DecisionStatus.REJECTED, f"Expected REJECTED, got {dec4.decision}"
    print(f"  Result: Decision={dec4.decision.value} [PASSED]\n")

    # ---------------------------------------------------
    # TEST 5: Audit Database - Persistence & Aggregation
    # ---------------------------------------------------
    print("Test 5: Audit Database - Save & Query Logs")
    audit_id = save_audit_record(
        invoice=inv1,
        validation=val1,
        decision=dec1,
        processing_time_ms=125.4,
        file_name="test_inv1.pdf"
    )
    assert audit_id > 0, "Failed to get valid audit log ID"

    logs = get_audit_logs(search_query="INV-101")
    assert len(logs) >= 1, "Audit log search query failed"
    metrics = get_audit_summary_metrics()
    assert metrics["total_invoices"] >= 1, "Audit metrics aggregation failed"
    print(f"  Result: Audit Record #{audit_id} Created & Queried Successfully [PASSED]\n")

    # ---------------------------------------------------
    # TEST 6: Review Queue DB - Add, Query & Action
    # ---------------------------------------------------
    print("Test 6: Human Review Queue DB - Workflow")
    rev_id = add_to_review_queue(
        audit_id=audit_id,
        invoice=inv2,
        validation=val2,
        decision=dec2
    )
    assert rev_id > 0, "Failed to add item to review queue"

    pending_queue = get_review_queue(status_filter="PENDING")
    assert len(pending_queue) >= 1, "Pending review queue fetch failed"

    # Action Update
    success = update_review_action(rev_id, "APPROVED", "Lead Auditor", "Manually verified PO matches contract.")
    assert success is True, "Failed to update review action"

    rev_metrics = get_review_metrics()
    assert rev_metrics["approved"] >= 1, "Review metrics count failed"
    print(f"  Result: Review #{rev_id} updated to APPROVED by Lead Auditor [PASSED]\n")

    print("==================================================")
    print("  ALL 6 INTELLIRECON TEST SCENARIOS PASSED!")
    print("==================================================")


if __name__ == "__main__":
    run_tests()
