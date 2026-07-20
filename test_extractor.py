from agents.extractor_agent import extract_invoice

text = """
Invoice Number : INV1002

Vendor : ABC Pvt Ltd

Invoice Date : 12/07/2026

PO Number : PO908

Amount : 15200

GST : 2736

Currency : INR
"""

invoice = extract_invoice(text)

print(invoice)