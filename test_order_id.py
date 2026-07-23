"""
Dynamic unit tests for Order ID fallback validation and decision routing.
"""

import sys
import os
from models.schemas import InvoiceSchema
from models.validator_schema import ValidationStatus
from models.decision_schema import DecisionStatus
from database.database import get_connection, find_purchase_order_by_order_id
from agents.validator_agent import validate_invoice
from agents.decision_agent import make_decision


def run_tests():
    print("==================================================")
    print("  RUNNING INTELLIRECON ORDER ID & FALLBACK TESTS")
    print("==================================================")

    conn = get_connection()
    c = conn.cursor()
    
    # 1. Fetch an APPROVED sample PO record
    c.execute("SELECT * FROM purchase_orders WHERE expected_decision = 'APPROVED' AND order_id IS NOT NULL LIMIT 1")
    row = c.fetchone()
    assert row is not None, "No APPROVED records found in database"
    approved_po = dict(row)
    
    # 2. Fetch a REJECTED sample PO record
    c.execute("SELECT * FROM purchase_orders WHERE expected_decision = 'REJECTED' AND order_id IS NOT NULL LIMIT 1")
    row = c.fetchone()
    assert row is not None, "No REJECTED records found in database"
    rejected_po = dict(row)
    
    conn.close()

    # Test 1: Order ID direct DB lookup
    order_id = approved_po["order_id"]
    po = find_purchase_order_by_order_id(order_id)
    assert po is not None, "Failed to find PO by Order ID"
    assert po["order_id"] == order_id, "Fetched PO order_id does not match"
    print("  Test 1: find_purchase_order_by_order_id [PASSED]")

    # Test 2: APPROVED Scenario validation
    # Invoice matches PO fields exactly
    inv_app = InvoiceSchema(
        invoice_number=approved_po["invoice_number"],
        order_id=approved_po["order_id"],
        seller_name=approved_po["seller_name"],
        buyer_name=approved_po["buyer_name"],
        invoice_date=approved_po["order_date"],
        amount=approved_po["amount"],
        currency=approved_po["currency"]
    )
    val_app = validate_invoice(inv_app)
    assert val_app.status == ValidationStatus.MATCHED, f"Expected MATCHED, got {val_app.status}"
    assert val_app.confidence == 100.0, f"Expected 100.0, got {val_app.confidence}"
    dec_app = make_decision(val_app)
    assert dec_app.decision == DecisionStatus.APPROVED, f"Expected APPROVED, got {dec_app.decision}"
    print("  Test 2: APPROVED scenario validation [PASSED]")

    # Test 3: REVIEW_REQUIRED Scenario validation
    # Create controlled minor discrepancy (e.g. shift date by 1 day) against an approved PO
    inv_rev = InvoiceSchema(
        invoice_number=approved_po["invoice_number"],
        order_id=approved_po["order_id"],
        seller_name=approved_po["seller_name"],
        buyer_name=approved_po["buyer_name"],
        invoice_date="2000-01-01",  # Shift date to trigger mismatch
        amount=approved_po["amount"],
        currency=approved_po["currency"]
    )
    val_rev = validate_invoice(inv_rev)
    assert val_rev.status == ValidationStatus.PARTIAL_MATCH, f"Expected PARTIAL_MATCH, got {val_rev.status}"
    assert 70.0 <= val_rev.confidence <= 94.0, f"Expected 70-94% confidence, got {val_rev.confidence}"
    dec_rev = make_decision(val_rev)
    assert dec_rev.decision == DecisionStatus.REVIEW_REQUIRED, f"Expected REVIEW_REQUIRED, got {dec_rev.decision}"
    print("  Test 3: REVIEW_REQUIRED scenario validation [PASSED]")

    # Test 4: REJECTED Scenario validation (with major discrepancies)
    # Using the generated REJECTED PO in DB where seller name, buyer name, and amount are mismatched.
    # The actual invoice would have seller = "SuperStore", buyer = actual name, amount = actual amount.
    inv_rej = InvoiceSchema(
        invoice_number=rejected_po["invoice_number"],
        order_id=rejected_po["order_id"],
        seller_name="SuperStore",
        buyer_name=rejected_po["buyer_name"],  # PO has buyer_name = "Wrong Buyer Inc"
        invoice_date=rejected_po["order_date"], # PO has date = "2000-01-01"
        amount=1.00,  # PO has amount = actual * 2 + 500
        currency=rejected_po["currency"]
    )
    val_rej = validate_invoice(inv_rej)
    assert val_rej.status == ValidationStatus.MAJOR_MISMATCH, f"Expected MAJOR_MISMATCH, got {val_rej.status}"
    assert val_rej.confidence < 70.0, f"Expected <70% confidence, got {val_rej.confidence}"
    dec_rej = make_decision(val_rej)
    assert dec_rej.decision == DecisionStatus.REJECTED, f"Expected REJECTED, got {dec_rej.decision}"
    print("  Test 4: REJECTED scenario validation [PASSED]")

    # Test 5: PO Precedence over Order ID
    # Include both PO Number and Order ID, validator should match by PO Number
    inv_po_prec = InvoiceSchema(
        invoice_number="INV-101",
        order_id="SOME_ORDER_ID_THAT_DOES_NOT_EXIST",
        po_number="PO1001",  # Valid PO number
        seller_name="ABC Pvt Ltd",
        buyer_name="ABC Industries",
        invoice_date="2026-07-10",
        amount=15000.0,
        currency="INR"
    )
    val_prec = validate_invoice(inv_po_prec)
    assert val_prec.status == ValidationStatus.MATCHED, f"Expected MATCHED, got {val_prec.status}"
    assert val_prec.matched_po_number == "PO1001"
    print("  Test 5: PO Precedence over Order ID [PASSED]")

    print("==================================================")
    print("  ALL ORDER ID FALLBACK TEST SCENARIOS PASSED!")
    print("==================================================")


if __name__ == "__main__":
    run_tests()
