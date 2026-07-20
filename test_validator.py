from agents.validator_agent import validate_invoice

from models.schemas import InvoiceSchema

invoice = InvoiceSchema(

    invoice_number="INV001",

    vendor_name="ABC Pvt Ltd",

    invoice_date="2026-07-10",

    po_number="PO1001",

    amount=15000,

    gst=2700,

    currency="INR"

)

result = validate_invoice(invoice)

print(result.model_dump())