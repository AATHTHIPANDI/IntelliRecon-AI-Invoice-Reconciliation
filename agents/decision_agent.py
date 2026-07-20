"""
Decision Agent Module for IntelliRecon Enterprise AI Invoice Reconciliation Platform.

This agent consumes ValidationResult from the Validator Agent and applies
automated business decision rules to determine final processing action:
- APPROVED: Automated straight-through processing.
- REVIEW_REQUIRED: Routes invoice to Human Review Queue.
- REJECTED: Automated rejection due to severe mismatch or invalid invoice data.

CRITICAL: This module does NOT perform field comparisons directly. It strictly consumes
ValidationResult produced by the Validator Agent.
"""

from models.validator_schema import ValidationResult, ValidationStatus
from models.decision_schema import DecisionResult, DecisionStatus


def make_decision(validation_result: ValidationResult) -> DecisionResult:
    """
    Evaluate ValidationResult and produce actionable DecisionResult.

    Decision Matrix:
    ----------------
    1. ValidationStatus.MATCHED (Confidence >= 95%):
       -> APPROVED (Auto-approve for processing)

    2. ValidationStatus.PARTIAL_MATCH (Confidence 80% - 94%):
       -> REVIEW_REQUIRED (Route to Human Review Queue for verification)

    3. ValidationStatus.MAJOR_MISMATCH (Confidence < 80%):
       -> REJECTED (Automated rejection due to significant field discrepancies)

    4. ValidationStatus.PO_NOT_FOUND:
       -> REVIEW_REQUIRED (Route to Human Review Queue for PO lookup/mapping)

    5. ValidationStatus.INVALID_INVOICE:
       -> REJECTED (Automated rejection due to missing core invoice attributes)

    Args:
        validation_result (ValidationResult): Output from Validator Agent.

    Returns:
        DecisionResult: Final decision object including recommended action and reason.
    """
    if not isinstance(validation_result, ValidationResult):
        raise TypeError("make_decision requires a valid ValidationResult instance.")

    status = validation_result.status
    confidence = validation_result.confidence
    po_number = validation_result.matched_po_number

    # Apply Decision Rules
    if status == ValidationStatus.MATCHED:
        decision = DecisionStatus.APPROVED
        action = "Proceed with automated payment processing and PO reconciliation."
        reason = (
            f"High-confidence match ({confidence:.1f}%) against Purchase Order {po_number or 'N/A'}. "
            "All critical fields match reference records."
        )

    elif status == ValidationStatus.PARTIAL_MATCH:
        decision = DecisionStatus.REVIEW_REQUIRED
        action = "Send to Human Review Queue for discrepancy verification."
        reason = (
            f"Partial match detected ({confidence:.1f}% confidence) against PO {po_number or 'N/A'}. "
            f"Found {len(validation_result.mismatches)} discrepancy/discrepancies requiring reviewer sign-off."
        )

    elif status == ValidationStatus.PO_NOT_FOUND:
        decision = DecisionStatus.REVIEW_REQUIRED
        action = "Send to Human Review Queue for manual Purchase Order assignment."
        reason = (
            "Purchase Order could not be identified or mapped automatically in the reference database."
        )

    elif status == ValidationStatus.MAJOR_MISMATCH:
        decision = DecisionStatus.REJECTED
        action = "Reject invoice and notify vendor of data discrepancies."
        reason = (
            f"Low validation confidence ({confidence:.1f}%). "
            f"Major discrepancies detected across key fields: {[m.field for m in validation_result.mismatches]}."
        )

    elif status == ValidationStatus.INVALID_INVOICE:
        decision = DecisionStatus.REJECTED
        action = "Reject invoice immediately due to unreadable or missing essential data."
        reason = (
            "Invoice parser failed to extract critical required fields (seller name, amount, or invoice number)."
        )

    else:
        # Safety fallback
        decision = DecisionStatus.REVIEW_REQUIRED
        action = "Send to Human Review Queue for manual audit."
        reason = f"Unrecognized validation status '{status}' encountered."

    return DecisionResult(
        decision=decision,
        confidence=confidence,
        recommended_action=action,
        reason=reason,
        validation_status=status,
        matched_po_number=po_number
    )
