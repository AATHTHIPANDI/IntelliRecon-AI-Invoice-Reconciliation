from typing import List
from models.validator_schema import FieldMatch

FIELD_WEIGHTS = {
    "seller_name": 30,
    "vendor_name": 30,  # Alias support
    "buyer_name": 20,
    "amount": 30,
    "currency": 10,
    "invoice_date": 10
}


def calculate_confidence(matched_fields: List[FieldMatch]) -> float:
    """
    Calculate weighted confidence score based on verified field matches.

    Weights:
    - seller_name: 30
    - buyer_name: 20
    - amount: 30
    - currency: 10
    - invoice_date: 10
    Total: 100

    Args:
        matched_fields (List[FieldMatch]): List of successful field matches.

    Returns:
        float: Weighted confidence score between 0.0 and 100.0.
    """
    if not matched_fields:
        return 0.0

    score = 0
    counted_fields = set()

    for match in matched_fields:
        field_name = match.field
        # Map vendor_name alias to seller_name to prevent double-counting
        canonical_field = "seller_name" if field_name == "vendor_name" else field_name

        if canonical_field not in counted_fields and canonical_field in FIELD_WEIGHTS:
            score += FIELD_WEIGHTS[canonical_field]
            counted_fields.add(canonical_field)

    return round(float(score), 2)