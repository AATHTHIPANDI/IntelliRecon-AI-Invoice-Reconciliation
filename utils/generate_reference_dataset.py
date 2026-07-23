"""
Reference Dataset Generator for IntelliRecon Enterprise AI Invoice Reconciliation Platform.
Parses existing invoice PDFs, generates reference Purchase Orders database records
with APPROVED, REVIEW_REQUIRED, and REJECTED case variations.
"""

import os
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import re
import glob
import sqlite3
import random
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from parsers.pdf_parser import extract_text_from_pdf
from config import PO_DATABASE_PATH

# Configure logging to console
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger("DatasetGenerator")


def parse_invoice_text(filepath: str) -> Optional[Dict[str, Any]]:
    """
    Extract invoice metadata from PDF text programmatically.
    """
    try:
        filename = os.path.basename(filepath)
        name_part = filename.replace("invoice_", "").replace(".pdf", "")
        parts = name_part.split("_")
        
        if len(parts) < 2:
            return None
            
        buyer_name = parts[0].strip()
        invoice_number = parts[1].strip()
        
        text = extract_text_from_pdf(filepath)
        if "Total: $0.00" in text or not text.strip() or "Balance Due: $0.00" in text:
            return None  # Ignore empty template files
            
        # Extract Order ID
        order_id_match = re.search(r"Order ID\s*:\s*([^\s\n]+)", text)
        order_id = order_id_match.group(1).strip() if order_id_match else None
        
        # Extract Date
        date_match = re.search(r"Date:\s*([^\n]+)", text)
        date_str = date_match.group(1).strip() if date_match else None
        invoice_date = None
        if date_str:
            for fmt in ("%b %d %Y", "%b %d, %Y", "%Y-%m-%d"):
                try:
                    invoice_date = datetime.strptime(date_str, fmt).strftime("%Y-%m-%d")
                    break
                except ValueError:
                    continue
                    
        # Extract Amount
        amount_match = re.search(r"Total:\s*\$([\d,]+\.\d{2})", text)
        if not amount_match:
            amount_match = re.search(r"Balance Due:\s*\$([\d,]+\.\d{2})", text)
        amount = float(amount_match.group(1).replace(",", "")) if amount_match else 0.0
        
        # Extract Item Name
        lines = text.split("\n")
        item_lines = []
        recording = False
        for line in lines:
            if "Item Quantity Rate Amount" in line:
                recording = True
                continue
            if "Subtotal:" in line or "Total:" in line or "Balance Due:" in line or "Notes:" in line:
                recording = False
            if recording:
                item_lines.append(line.strip())
        item_name = " ".join(item_lines).strip()
        
        # Extract Ship To
        ship_lines = []
        recording_ship = False
        for line in lines:
            if "Ship Mode:" in line:
                recording_ship = True
                continue
            if "Balance Due:" in line or "Item Quantity" in line:
                recording_ship = False
            if recording_ship:
                ship_lines.append(line.strip())
                
        ship_text = " ".join(ship_lines)
        ship_text = ship_text.replace(buyer_name, "").strip()
        ship_to = ship_text
        
        seller_name = "SuperStore" if "SuperStore" in text else "Unknown"
        currency = "USD" if "$" in text else "Unknown"
        
        return {
            "invoice_number": invoice_number,
            "order_id": order_id,
            "invoice_date": invoice_date,
            "seller_name": seller_name,
            "buyer_name": buyer_name,
            "ship_to": ship_to,
            "item_name": item_name,
            "amount": amount,
            "currency": currency
        }
    except Exception as e:
        logger.error(f"Error parsing PDF '{filepath}': {e}")
        return None


def generate_reference_dataset(pdf_folder: str, db_path: str):
    """
    Main orchestrator function for dataset generation.
    """
    logger.info(f"Scanning directory: {pdf_folder}")
    pdf_files = glob.glob(os.path.join(pdf_folder, "*.pdf"))
    logger.info(f"Found {len(pdf_files)} PDF files.")

    valid_invoices = []
    for f in pdf_files:
        meta = parse_invoice_text(f)
        if meta:
            valid_invoices.append(meta)

    # Filter to ensure order_id uniqueness across the generated reference dataset
    seen_order_ids = set()
    unique_invoices = []
    for item in valid_invoices:
        oid = item["order_id"]
        if oid and oid not in seen_order_ids:
            seen_order_ids.add(oid)
            unique_invoices.append(item)

    total_valid = len(unique_invoices)
    logger.info(f"Successfully extracted metadata for {total_valid} unique order_id invoices (excluding duplicates and empty ones).")

    if total_valid == 0:
        logger.error("No valid invoices found to generate dataset.")
        return

    # Randomly shuffle and split into three groups: ~33% Approved, ~33% Review Required, ~33% Rejected
    random.seed(42)  # Set seed for reproducible split
    random.shuffle(unique_invoices)

    n_approve = total_valid // 3
    n_review = total_valid // 3
    
    approve_list = unique_invoices[:n_approve]
    review_list = unique_invoices[n_approve:n_approve + n_review]
    reject_list = unique_invoices[n_approve + n_review:]

    logger.info(f"Split distribution: APPROVED={len(approve_list)}, REVIEW_REQUIRED={len(review_list)}, REJECTED={len(reject_list)}")

    records = []
    
    # 1. Process Approved: Exact Match
    for item in approve_list:
        records.append({
            "po_number": f"PO-A-{item['invoice_number']}",
            "seller_name": item["seller_name"],
            "amount": item["amount"],
            "currency": item["currency"],
            "order_date": item["invoice_date"],
            "buyer_name": item["buyer_name"],
            "order_id": item["order_id"],
            "invoice_number": item["invoice_number"],
            "ship_to": item["ship_to"],
            "item_name": item["item_name"],
            "expected_decision": "APPROVED",
            "scenario_type": "APPROVED"
        })

    # 2. Process Review Required: Small differences
    # Cycle through different minor mismatch scenarios
    scenarios_review = ["BUYER_TYPO", "AMOUNT_DIFF", "DATE_SHIFT"]
    for idx, item in enumerate(review_list):
        scenario = scenarios_review[idx % len(scenarios_review)]
        
        db_buyer = item["buyer_name"]
        db_amount = item["amount"]
        db_date = item["invoice_date"]

        if scenario == "BUYER_TYPO":
            # Modify last character of buyer name
            if db_buyer:
                db_buyer = db_buyer[:-1] + ("s" if db_buyer[-1] != "s" else "z")
        elif scenario == "AMOUNT_DIFF":
            # Shift amount by a small difference (exceeding 0.01 tolerance)
            db_amount = round(item["amount"] + 2.00, 2)
        elif scenario == "DATE_SHIFT":
            # Shift date by 1 day
            if db_date:
                try:
                    dt = datetime.strptime(db_date, "%Y-%m-%d")
                    db_date = (dt + timedelta(days=1)).strftime("%Y-%m-%d")
                except ValueError:
                    pass

        records.append({
            "po_number": f"PO-R-{item['invoice_number']}",
            "seller_name": item["seller_name"],
            "amount": db_amount,
            "currency": item["currency"],
            "order_date": db_date,
            "buyer_name": db_buyer,
            "order_id": item["order_id"],
            "invoice_number": item["invoice_number"],
            "ship_to": item["ship_to"],
            "item_name": item["item_name"],
            "expected_decision": "REVIEW_REQUIRED",
            "scenario_type": scenario
        })

    # 3. Process Rejected: Major discrepancies
    for item in reject_list:
        records.append({
            "po_number": f"PO-J-{item['invoice_number']}",
            "seller_name": "Wrong Seller Corp",
            "amount": round(item["amount"] * 2 + 500.00, 2),
            "currency": item["currency"],
            "order_date": "2000-01-01",  # Completely wrong date
            "buyer_name": "Wrong Buyer Inc",
            "order_id": item["order_id"],
            "invoice_number": item["invoice_number"],
            "ship_to": item["ship_to"],
            "item_name": "Generic Office Supplies",
            "expected_decision": "REJECTED",
            "scenario_type": "MAJOR_MISMATCH"
        })

    # Connect to SQLite database and write data
    logger.info(f"Connecting to SQLite database: {db_path}")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Re-initialize the purchase_orders table schema
    cursor.execute("DROP TABLE IF EXISTS purchase_orders")
    cursor.execute("""
    CREATE TABLE purchase_orders (
        po_number TEXT PRIMARY KEY,
        seller_name TEXT NOT NULL,
        amount REAL NOT NULL,
        currency TEXT NOT NULL,
        order_date TEXT,
        buyer_name TEXT,
        order_id TEXT UNIQUE,
        invoice_number TEXT,
        ship_to TEXT,
        item_name TEXT,
        expected_decision TEXT,
        scenario_type TEXT
    )
    """)

    cursor.executemany(
        """
        INSERT OR IGNORE INTO purchase_orders (
            po_number, seller_name, amount, currency, order_date, buyer_name,
            order_id, invoice_number, ship_to, item_name, expected_decision, scenario_type
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            (
                r["po_number"], r["seller_name"], r["amount"], r["currency"], r["order_date"], r["buyer_name"],
                r["order_id"], r["invoice_number"], r["ship_to"], r["item_name"], r["expected_decision"], r["scenario_type"]
            )
            for r in records
        ]
    )

    # Insert back the original demo sample purchase orders for backward compatibility
    original_samples = [
        ("PO1001", "ABC Pvt Ltd", 15000.00, "INR", "2026-07-10", "ABC Industries", None, None, None, None, "APPROVED", "SAMPLE"),
        ("PO1002", "XYZ Technologies", 22000.00, "INR", "2026-07-15", "Tech Solutions", None, None, None, None, "APPROVED", "SAMPLE"),
        ("PO1003", "Infosys", 125000.00, "INR", "2026-07-18", "OpenAI", None, None, None, None, "APPROVED", "SAMPLE"),
        # The SuperStore sample invoices in old DB will be handled by our generated entries, but let's put them back as well
        ("ES-2012-ZD2192564-40960", "SuperStore", 2078.96, "USD", "2012-02-21", "Zuschuss Donatelli", "ES-2012-ZD2192564-40960", "18672", None, None, "APPROVED", "SAMPLE"),
        ("ES-2013-VD21670139-41293", "SuperStore", 718.64, "USD", "2013-01-19", "Valerie Dominguez", "ES-2013-VD21670139-41293", "19175", None, None, "APPROVED", "SAMPLE"),
        ("IN-2012-VT2170027-41230", "SuperStore", 6590.50, "USD", "2012-11-17", "Valerie Takahito", "IN-2012-VT2170027-41230", "22655", None, None, "APPROVED", "SAMPLE")
    ]

    cursor.executemany(
        """
        INSERT OR IGNORE INTO purchase_orders (
            po_number, seller_name, amount, currency, order_date, buyer_name,
            order_id, invoice_number, ship_to, item_name, expected_decision, scenario_type
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        original_samples
    )

    conn.commit()
    conn.close()

    logger.info("Database generation and population completed successfully!")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Generate reference database from invoices.")
    parser.add_argument("--folder", default="1000+ PDF_Invoice_Folder", help="Path to invoice PDFs folder.")
    parser.add_argument("--db", default=PO_DATABASE_PATH, help="Path to SQLite database output.")
    args = parser.parse_args()

    generate_reference_dataset(args.folder, args.db)
