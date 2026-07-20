from typing import List, Optional, Tuple, Dict, Any
from datetime import datetime
from models.schemas import InvoiceSchema

try:
    from rapidfuzz import fuzz
    def _ratio(s1: str, s2: str) -> float:
        return fuzz.token_sort_ratio(s1, s2)
except ImportError:
    from difflib import SequenceMatcher
    def _ratio(s1: str, s2: str) -> float:
        s1_clean = " ".join(sorted(s1.lower().split()))
        s2_clean = " ".join(sorted(s2.lower().split()))
        return SequenceMatcher(None, s1_clean, s2_clean).ratio() * 100.0


def score_purchase_order(invoice: InvoiceSchema, purchase_order: Dict[str, Any]) -> float:
    """
    Score a Purchase Order candidate against an invoice across 5 dimensions:
    - Seller Similarity (Weight: 30)
    - Buyer Similarity (Weight: 20)
    - Amount Difference (Weight: 30)
    - Currency (Weight: 10)
    - Invoice Date Proximity (Weight: 10)

    Args:
        invoice (InvoiceSchema): The extracted invoice schema.
        purchase_order (Dict[str, Any]): Candidate Purchase Order dict.

    Returns:
        float: Composite similarity score between 0.0 and 100.0.
    """
    score = 0.0

    # 1. Seller Similarity (Max 30)
    inv_seller = invoice.seller_name or invoice.vendor_name or ""
    po_seller = purchase_order.get("seller_name") or ""
    if inv_seller and po_seller:
        seller_ratio = _ratio(str(inv_seller), str(po_seller))
        score += (seller_ratio / 100.0) * 30.0

    # 2. Buyer Similarity (Max 20)
    inv_buyer = invoice.buyer_name or ""
    po_buyer = purchase_order.get("buyer_name") or ""
    if inv_buyer and po_buyer:
        buyer_ratio = _ratio(str(inv_buyer), str(po_buyer))
        score += (buyer_ratio / 100.0) * 20.0

    # 3. Amount Proximity (Max 30)
    inv_amount = invoice.amount
    po_amount = purchase_order.get("amount")
    if inv_amount is not None and po_amount is not None and po_amount > 0:
        diff = abs(float(inv_amount) - float(po_amount))
        pct_diff = diff / float(po_amount)
        if diff == 0:
            score += 30.0
        elif pct_diff <= 0.01:  # within 1%
            score += 27.0
        elif pct_diff <= 0.05:  # within 5%
            score += 20.0
        elif pct_diff <= 0.10:  # within 10%
            score += 10.0

    # 4. Currency Match (Max 10)
    inv_currency = (invoice.currency or "").strip().upper()
    po_currency = (purchase_order.get("currency") or "").strip().upper()
    if inv_currency and po_currency and inv_currency == po_currency:
        score += 10.0

    # 5. Invoice Date Proximity (Max 10)
    inv_date = invoice.invoice_date
    po_date = purchase_order.get("order_date")
    if inv_date and po_date:
        inv_date_str = str(inv_date).strip()
        po_date_str = str(po_date).strip()
        if inv_date_str == po_date_str:
            score += 10.0
        else:
            for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%m/%d/%Y", "%Y/%m/%d"):
                try:
                    dt_inv = datetime.strptime(inv_date_str, fmt)
                    dt_po = datetime.strptime(po_date_str, fmt)
                    days_diff = abs((dt_inv - dt_po).days)
                    if days_diff <= 7:
                        score += 8.0
                    elif days_diff <= 30:
                        score += 5.0
                    break
                except ValueError:
                    continue

    return round(score, 2)


def rank_purchase_orders(
    invoice: InvoiceSchema,
    candidates: List[Dict[str, Any]]
) -> Tuple[Optional[Dict[str, Any]], float]:
    """
    Rank all candidate Purchase Orders against an invoice and return the highest-scoring candidate.

    Args:
        invoice (InvoiceSchema): The extracted invoice.
        candidates (List[Dict[str, Any]]): List of Purchase Order candidate dicts.

    Returns:
        Tuple[Optional[Dict[str, Any]], float]: Best matching candidate PO dict and its composite score.
    """
    if not candidates:
        return None, 0.0

    best_po = None
    best_score = -1.0

    for candidate in candidates:
        current_score = score_purchase_order(invoice, candidate)
        if current_score > best_score:
            best_score = current_score
            best_po = candidate

    return best_po, max(best_score, 0.0)