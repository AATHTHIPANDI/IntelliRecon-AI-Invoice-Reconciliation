from enum import Enum
from typing import Any, List, Optional
from pydantic import BaseModel, Field


class ValidationStatus(str, Enum):
    MATCHED = "MATCHED"
    PARTIAL_MATCH = "PARTIAL_MATCH"
    MAJOR_MISMATCH = "MAJOR_MISMATCH"
    PO_NOT_FOUND = "PO_NOT_FOUND"
    INVALID_INVOICE = "INVALID_INVOICE"


class Severity(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


class FieldMatch(BaseModel):
    field: str
    invoice_value: Any
    reference_value: Any


class FieldMismatch(BaseModel):
    field: str
    invoice_value: Any
    reference_value: Any
    severity: Severity
    reason: str


class ValidationSummary(BaseModel):
    total_checks: int
    passed: int
    failed: int


class ValidationResult(BaseModel):
    status: ValidationStatus
    confidence: float
    matched_po_number: Optional[str] = None
    matched_seller: Optional[str] = None
    matched_buyer: Optional[str] = None
    summary: ValidationSummary
    matched_fields: List[FieldMatch] = Field(default_factory=list)
    mismatches: List[FieldMismatch] = Field(default_factory=list)