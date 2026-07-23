from typing import Optional, List, Dict, Any
from models.schemas import InvoiceSchema
from models.validator_schema import (
    ValidationResult,
    ValidationSummary,
    ValidationStatus,
    FieldMatch,
    FieldMismatch,
    Severity
)
from database.database import find_purchase_order, find_candidate_purchase_orders, find_purchase_order_by_order_id
from utils.matcher import (
    compare_seller,
    compare_buyer,
    compare_amount,
    compare_currency,
    compare_date
)
from utils.confidence import calculate_confidence
from utils.scoring import rank_purchase_orders


def is_invalid_invoice(invoice: Optional[InvoiceSchema]) -> bool:
    """
    Check if essential invoice fields are missing.
    An invoice is considered invalid if it is None or lacks critical fields
    such as both seller/vendor name and amount.
    """
    if not invoice:
        return True

    seller = invoice.seller_name or invoice.vendor_name
    if seller is None and invoice.amount is None and invoice.invoice_number is None:
        return True

    return False


def validate_invoice(invoice: InvoiceSchema) -> ValidationResult:
    """
    Orchestrate invoice validation against Purchase Order records.

    Pipeline
    --------
    1. Check if essential invoice fields exist (return INVALID_INVOICE if missing).
    2. Workflow Selection:
       - Workflow 1 (PO Number present): Direct DB lookup using find_purchase_order().
       - Workflow 2 (PO Number absent): Score all POs using rank_purchase_orders() and select best candidate.
    3. If PO not found, return PO_NOT_FOUND status.
    4. Execute field comparisons via matcher.py.
    5. Calculate weighted confidence via confidence.py.
    6. Assign status (MATCHED >= 95%, PARTIAL_MATCH >= 80%, MAJOR_MISMATCH < 80%).
    7. Return ValidationResult.

    Args:
        invoice (InvoiceSchema): The extracted invoice object.

    Returns:
        ValidationResult: Complete validation audit result.
    """
    # -------------------------------------------------------
    # Step 1: Validate essential invoice content
    # -------------------------------------------------------
    if is_invalid_invoice(invoice):
        return ValidationResult(
            status=ValidationStatus.INVALID_INVOICE,
            confidence=0.0,
            summary=ValidationSummary(total_checks=0, passed=0, failed=1),
            matched_fields=[],
            mismatches=[
                FieldMismatch(
                    field="invoice",
                    invoice_value=None,
                    reference_value=None,
                    severity=Severity.HIGH,
                    reason="Essential invoice fields (seller, amount, invoice number) are missing."
                )
            ]
        )

    matched_po: Optional[Dict[str, Any]] = None

    # -------------------------------------------------------
    # Step 2: Workflow Selection
    # -------------------------------------------------------
    if invoice.po_number and str(invoice.po_number).strip():
        # Workflow 1: Direct Search
        matched_po = find_purchase_order(invoice.po_number)
        if not matched_po:
            return ValidationResult(
                status=ValidationStatus.PO_NOT_FOUND,
                confidence=0.0,
                summary=ValidationSummary(total_checks=1, passed=0, failed=1),
                matched_fields=[],
                mismatches=[
                    FieldMismatch(
                        field="po_number",
                        invoice_value=invoice.po_number,
                        reference_value=None,
                        severity=Severity.HIGH,
                        reason=f"Specified Purchase Order '{invoice.po_number}' was not found in the database."
                    )
                ]
            )
    elif invoice.order_id and str(invoice.order_id).strip():
        # Workflow 1.5: Direct Search by Order ID
        matched_po = find_purchase_order_by_order_id(invoice.order_id)
        if not matched_po:
            return ValidationResult(
                status=ValidationStatus.PO_NOT_FOUND,
                confidence=0.0,
                summary=ValidationSummary(total_checks=1, passed=0, failed=1),
                matched_fields=[],
                mismatches=[
                    FieldMismatch(
                        field="order_id",
                        invoice_value=invoice.order_id,
                        reference_value=None,
                        severity=Severity.HIGH,
                        reason=f"Specified Order ID '{invoice.order_id}' was not found in the database."
                    )
                ]
            )
    else:
        # Workflow 2: Candidate Ranking
        candidates = find_candidate_purchase_orders()
        if not candidates:
            return ValidationResult(
                status=ValidationStatus.PO_NOT_FOUND,
                confidence=0.0,
                summary=ValidationSummary(total_checks=1, passed=0, failed=1),
                matched_fields=[],
                mismatches=[
                    FieldMismatch(
                        field="po_number",
                        invoice_value=None,
                        reference_value=None,
                        severity=Severity.HIGH,
                        reason="No Purchase Orders exist in reference database for candidate ranking."
                    )
                ]
            )

        best_candidate, best_score = rank_purchase_orders(invoice, candidates)
        if best_candidate and best_score >= 15.0:  # Minimum candidate match threshold
            matched_po = best_candidate
        else:
            return ValidationResult(
                status=ValidationStatus.PO_NOT_FOUND,
                confidence=0.0,
                summary=ValidationSummary(total_checks=1, passed=0, failed=1),
                matched_fields=[],
                mismatches=[
                    FieldMismatch(
                        field="po_number",
                        invoice_value=None,
                        reference_value=None,
                        severity=Severity.HIGH,
                        reason="No candidate Purchase Order matched the invoice with sufficient confidence."
                    )
                ]
            )

    # -------------------------------------------------------
    # Step 3: Compare Fields via Matcher Module
    # -------------------------------------------------------
    seller_input = invoice.seller_name or invoice.vendor_name
    comparison_results = [
        compare_seller(seller_input, matched_po.get("seller_name")),
        compare_buyer(invoice.buyer_name, matched_po.get("buyer_name")),
        compare_amount(invoice.amount, matched_po.get("amount")),
        compare_currency(invoice.currency, matched_po.get("currency")),
        compare_date(invoice.invoice_date, matched_po.get("order_date"))
    ]

    matched_fields: List[FieldMatch] = []
    mismatches: List[FieldMismatch] = []

    for result in comparison_results:
        if isinstance(result, FieldMatch):
            matched_fields.append(result)
        elif isinstance(result, FieldMismatch):
            mismatches.append(result)

    # -------------------------------------------------------
    # Step 4: Calculate Weighted Confidence & Validation Status
    # -------------------------------------------------------
    confidence = calculate_confidence(matched_fields)

    if confidence >= 95.0:
        status = ValidationStatus.MATCHED
    elif confidence >= 80.0:
        status = ValidationStatus.PARTIAL_MATCH
    else:
        status = ValidationStatus.MAJOR_MISMATCH

    summary = ValidationSummary(
        total_checks=len(comparison_results),
        passed=len(matched_fields),
        failed=len(mismatches)
    )

    # -------------------------------------------------------
    # Step 5: Construct ValidationResult
    # -------------------------------------------------------
    return ValidationResult(
        status=status,
        confidence=confidence,
        matched_po_number=matched_po.get("po_number"),
        matched_seller=matched_po.get("seller_name"),
        matched_buyer=matched_po.get("buyer_name"),
        summary=summary,
        matched_fields=matched_fields,
        mismatches=mismatches
    )