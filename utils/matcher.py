from typing import Optional, Union
from datetime import datetime
from models.validator_schema import FieldMatch, FieldMismatch, Severity


def compare_seller(
    invoice_seller: Optional[str],
    po_seller: Optional[str]
) -> Union[FieldMatch, FieldMismatch]:
    """
    Compare invoice seller name with purchase order seller name (exact case-insensitive match).
    """
    if not invoice_seller or not po_seller:
        return FieldMismatch(
            field="seller_name",
            invoice_value=invoice_seller,
            reference_value=po_seller,
            severity=Severity.HIGH,
            reason="Missing seller name."
        )

    if str(invoice_seller).strip().lower() == str(po_seller).strip().lower():
        return FieldMatch(
            field="seller_name",
            invoice_value=invoice_seller,
            reference_value=po_seller
        )

    return FieldMismatch(
        field="seller_name",
        invoice_value=invoice_seller,
        reference_value=po_seller,
        severity=Severity.HIGH,
        reason=f"Seller name mismatch: '{invoice_seller}' vs '{po_seller}'."
    )


def compare_buyer(
    invoice_buyer: Optional[str],
    po_buyer: Optional[str]
) -> Union[FieldMatch, FieldMismatch]:
    """
    Compare invoice buyer name with purchase order buyer name (exact case-insensitive match).
    """
    if not invoice_buyer or not po_buyer:
        return FieldMismatch(
            field="buyer_name",
            invoice_value=invoice_buyer,
            reference_value=po_buyer,
            severity=Severity.MEDIUM,
            reason="Missing buyer name."
        )

    if str(invoice_buyer).strip().lower() == str(po_buyer).strip().lower():
        return FieldMatch(
            field="buyer_name",
            invoice_value=invoice_buyer,
            reference_value=po_buyer
        )

    return FieldMismatch(
        field="buyer_name",
        invoice_value=invoice_buyer,
        reference_value=po_buyer,
        severity=Severity.MEDIUM,
        reason=f"Buyer name mismatch: '{invoice_buyer}' vs '{po_buyer}'."
    )


def compare_currency(
    invoice_currency: Optional[str],
    po_currency: Optional[str]
) -> Union[FieldMatch, FieldMismatch]:
    """
    Compare invoice currency with purchase order currency (exact case-insensitive match).
    """
    if not invoice_currency or not po_currency:
        return FieldMismatch(
            field="currency",
            invoice_value=invoice_currency,
            reference_value=po_currency,
            severity=Severity.HIGH,
            reason="Missing currency."
        )

    if str(invoice_currency).strip().upper() == str(po_currency).strip().upper():
        return FieldMatch(
            field="currency",
            invoice_value=invoice_currency,
            reference_value=po_currency
        )

    return FieldMismatch(
        field="currency",
        invoice_value=invoice_currency,
        reference_value=po_currency,
        severity=Severity.HIGH,
        reason=f"Currency mismatch: '{invoice_currency}' vs '{po_currency}'."
    )


def compare_amount(
    invoice_amount: Optional[float],
    po_amount: Optional[float],
    tolerance: float = 0.01
) -> Union[FieldMatch, FieldMismatch]:
    """
    Compare invoice amount with purchase order amount within configurable numeric tolerance.
    """
    if invoice_amount is None or po_amount is None:
        return FieldMismatch(
            field="amount",
            invoice_value=invoice_amount,
            reference_value=po_amount,
            severity=Severity.HIGH,
            reason="Missing amount."
        )

    difference = abs(float(invoice_amount) - float(po_amount))

    if difference <= tolerance:
        return FieldMatch(
            field="amount",
            invoice_value=invoice_amount,
            reference_value=po_amount
        )

    return FieldMismatch(
        field="amount",
        invoice_value=invoice_amount,
        reference_value=po_amount,
        severity=Severity.HIGH,
        reason=f"Amount variance of {difference:.2f} exceeds tolerance of {tolerance:.2f}."
    )


def compare_date(
    invoice_date: Optional[str],
    po_date: Optional[str],
    tolerance_days: int = 0
) -> Union[FieldMatch, FieldMismatch]:
    """
    Compare invoice date with purchase order order_date.
    Supports string matching and optional day-based date tolerance.
    """
    if not invoice_date or not po_date:
        return FieldMismatch(
            field="invoice_date",
            invoice_value=invoice_date,
            reference_value=po_date,
            severity=Severity.LOW,
            reason="Missing date value."
        )

    clean_inv_date = str(invoice_date).strip()
    clean_po_date = str(po_date).strip()

    if clean_inv_date == clean_po_date:
        return FieldMatch(
            field="invoice_date",
            invoice_value=invoice_date,
            reference_value=po_date
        )

    # Try parsing dates if tolerance_days > 0
    if tolerance_days > 0:
        for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%m/%d/%Y", "%Y/%m/%d"):
            try:
                dt_inv = datetime.strptime(clean_inv_date, fmt)
                dt_po = datetime.strptime(clean_po_date, fmt)
                days_diff = abs((dt_inv - dt_po).days)
                if days_diff <= tolerance_days:
                    return FieldMatch(
                        field="invoice_date",
                        invoice_value=invoice_date,
                        reference_value=po_date
                    )
                break
            except ValueError:
                continue

    return FieldMismatch(
        field="invoice_date",
        invoice_value=invoice_date,
        reference_value=po_date,
        severity=Severity.MEDIUM,
        reason=f"Date mismatch: '{invoice_date}' vs '{po_date}'."
    )


def compare_text(
    field: str,
    invoice_value: Optional[str],
    reference_value: Optional[str]
) -> Union[FieldMatch, FieldMismatch]:
    """
    Generic text comparison helper for backward compatibility.
    """
    if invoice_value is None or reference_value is None:
        return FieldMismatch(
            field=field,
            invoice_value=invoice_value,
            reference_value=reference_value,
            severity=Severity.HIGH,
            reason="Missing value."
        )

    if str(invoice_value).strip().lower() == str(reference_value).strip().lower():
        return FieldMatch(
            field=field,
            invoice_value=invoice_value,
            reference_value=reference_value
        )

    return FieldMismatch(
        field=field,
        invoice_value=invoice_value,
        reference_value=reference_value,
        severity=Severity.MEDIUM,
        reason="Values do not match."
    )