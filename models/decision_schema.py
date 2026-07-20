from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field
from models.validator_schema import ValidationStatus


class DecisionStatus(str, Enum):
    APPROVED = "APPROVED"
    REVIEW_REQUIRED = "REVIEW_REQUIRED"
    REJECTED = "REJECTED"


class DecisionResult(BaseModel):
    """
    Structured result returned by the Decision Agent.
    """
    decision: DecisionStatus = Field(..., description="Final operational decision")
    confidence: float = Field(..., description="Weighted confidence score from validation")
    recommended_action: str = Field(..., description="Recommended workflow action")
    reason: str = Field(..., description="Detailed rationale behind the decision")
    validation_status: ValidationStatus = Field(..., description="Validation status from Validator Agent")
    matched_po_number: Optional[str] = Field(None, description="Matched Purchase Order Number if available")
