import json

from services.groq_service import generate
from models.schemas import InvoiceSchema


def extract_invoice(raw_text: str):
    """
    Extract structured invoice information from raw invoice text.

    Args:
        raw_text (str): Text extracted from the invoice.

    Returns:
        InvoiceSchema: Validated invoice object.
    """
    prompt = f"""
    You are an expert AI Invoice Information Extraction Agent.

    Your ONLY task is to extract structured information from the invoice.

    Return ONLY valid JSON.
    Do NOT return markdown.
    Do NOT return explanations.
    Do NOT wrap the JSON inside ```.

    --------------------------
    EXTRACTION RULES
    --------------------------

    1. Seller Name
    - The company issuing the invoice.
    - Usually appears at the top of the invoice.
    - Never confuse this with the customer.

    2. Buyer Name
    - The customer receiving the invoice.
    - Usually appears after:
        • Bill To
        • Customer
        • Sold To
        • Invoice To
        • Purchaser

    3. Invoice Number
    - Extract the invoice number exactly as written.

    4. Invoice Date
    - Convert every date into YYYY-MM-DD format.

    5. Purchase Order Number
    - Extract only if explicitly present.
    - If not present, return null.

    6. Order ID
    - Extract only if explicitly present.
    - If not present, return null.

    7. Total Amount
    - Extract the FINAL invoice total.
    - Ignore subtotal, tax, shipping, discount, line-item totals.

    8. Currency
    Determine the currency using the following rules:

    $  -> USD
    ₹  -> INR
    €  -> EUR
    £  -> GBP
    ¥  -> JPY

    If an ISO currency code (USD, INR, EUR, etc.) is present,
    prefer that.

    If the currency cannot be determined,
    return null.

    9. GST / Tax
    Extract GST/VAT/Tax amount if present.
    Otherwise return null.

    --------------------------
    IMPORTANT
    --------------------------

    • Never guess values.

    • Never swap Seller and Buyer.

    • If a field is missing,
    return null.

    • Preserve names exactly as written.

    --------------------------
    OUTPUT FORMAT
    --------------------------

    Return ONLY this JSON structure:

    {{
        "invoice_number": "",
        "order_id": null,
        "seller_name": "",
        "buyer_name": "",
        "invoice_date": "",
        "po_number": null,
        "amount": 0,
        "currency": "",
        "gst": null
    }}

    --------------------------
    INVOICE
    --------------------------

    {raw_text}
    """

    response = generate(prompt)

    try:
        data = json.loads(response)

    except json.JSONDecodeError:
        raise ValueError(
            f"Extractor Agent returned invalid JSON.\n\nResponse:\n{response}"
        )

    invoice = InvoiceSchema(**data)

    return {
        "invoice": invoice,
        "raw_response": response,
        "model": "llama-3.3-70b-versatile"
    }