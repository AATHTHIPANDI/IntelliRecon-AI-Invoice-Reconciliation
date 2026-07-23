import os
import sqlite3

DATABASE = "reference_data/purchase_orders.db"


def initialize_database():

    os.makedirs("reference_data", exist_ok=True)

    connection = sqlite3.connect(DATABASE)
    cursor = connection.cursor()

    # Purchase Order Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS purchase_orders (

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

    sample_data = [

        # --------------------------
        # Demo Purchase Orders
        # --------------------------

        (
            "PO1001",
            "ABC Pvt Ltd",
            15000.00,
            "INR",
            "2026-07-10",
            "ABC Industries"
        ),

        (
            "PO1002",
            "XYZ Technologies",
            22000.00,
            "INR",
            "2026-07-15",
            "Tech Solutions"
        ),

        (
            "PO1003",
            "Infosys",
            125000.00,
            "INR",
            "2026-07-18",
            "OpenAI"
        ),

        # --------------------------
        # SuperStore Sample Invoices
        # --------------------------

        (
            "ES-2012-ZD2192564-40960",
            "SuperStore",
            2078.96,
            "USD",
            "2012-02-21",
            "Zuschuss Donatelli"
        ),

        (
            "ES-2013-VD21670139-41293",
            "SuperStore",
            718.64,
            "USD",
            "2013-01-19",
            "Valerie Dominguez"
        ),

        (
            "IN-2012-VT2170027-41230",
            "SuperStore",
            6590.50,
            "USD",
            "2012-11-17",
            "Valerie Takahito"
        )

    ]

    cursor.executemany(
        """
        INSERT OR IGNORE INTO purchase_orders
        (
            po_number,
            seller_name,
            amount,
            currency,
            order_date,
            buyer_name
        )
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        sample_data
    )

    connection.commit()
    connection.close()


if __name__ == "__main__":
    initialize_database()
    print("✅ Purchase Orders database initialized successfully.")