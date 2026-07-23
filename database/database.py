import sqlite3
import os
from typing import Optional, List, Dict, Any

DATABASE = "reference_data/purchase_orders.db"

_MIGRATED = False


def migrate_database():
    """
    Ensure the purchase_orders table has the order_id column and other extra fields.
    Runs once at connection time.
    """
    global _MIGRATED
    if _MIGRATED:
        return

    if not os.path.exists(DATABASE):
        return

    try:
        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()
        cursor.execute("PRAGMA table_info(purchase_orders)")
        columns = [row[1] for row in cursor.fetchall()]

        if columns:
            modified = False
            if "order_id" not in columns:
                cursor.execute("ALTER TABLE purchase_orders ADD COLUMN order_id TEXT UNIQUE")
                modified = True
            for col in ["invoice_number", "ship_to", "item_name", "expected_decision", "scenario_type"]:
                if col not in columns:
                    cursor.execute(f"ALTER TABLE purchase_orders ADD COLUMN {col} TEXT")
                    modified = True
            if modified:
                conn.commit()
        conn.close()
        _MIGRATED = True
    except Exception:
        pass


def get_connection() -> sqlite3.Connection:
    """
    Create and return a SQLite connection with Row factory enabled.
    """
    if not os.path.exists(DATABASE):
        # Fallback to initialize database if file is missing
        from database.init_db import initialize_database
        initialize_database()

    migrate_database()

    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def find_purchase_order(po_number: Optional[str]) -> Optional[Dict[str, Any]]:
    """
    Find a Purchase Order using its exact PO Number.

    Args:
        po_number (Optional[str]): Purchase Order identification number.

    Returns:
        Optional[Dict[str, Any]]: Dictionary containing PO details if found, else None.
    """
    if not po_number or not str(po_number).strip():
        return None

    clean_po = str(po_number).strip()

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT po_number, seller_name, buyer_name, amount, currency, order_date, order_id
        FROM purchase_orders
        WHERE LOWER(po_number) = LOWER(?)
        """,
        (clean_po,)
    )

    row = cursor.fetchone()
    conn.close()

    return dict(row) if row else None


def find_purchase_order_by_order_id(order_id: Optional[str]) -> Optional[Dict[str, Any]]:
    """
    Find a Purchase Order using its exact Order ID.

    Args:
        order_id (Optional[str]): Order ID identification string.

    Returns:
        Optional[Dict[str, Any]]: Dictionary containing PO details if found, else None.
    """
    if not order_id or not str(order_id).strip():
        return None

    clean_order_id = str(order_id).strip()

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT po_number, seller_name, buyer_name, amount, currency, order_date, order_id
        FROM purchase_orders
        WHERE LOWER(order_id) = LOWER(?)
        """,
        (clean_order_id,)
    )

    row = cursor.fetchone()
    conn.close()

    return dict(row) if row else None


def find_candidate_purchase_orders() -> List[Dict[str, Any]]:
    """
    Return all Purchase Orders for candidate scoring when invoice lacks a PO Number.

    Returns:
        List[Dict[str, Any]]: List of Purchase Order dictionaries.
    """
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT po_number, seller_name, buyer_name, amount, currency, order_date, order_id
        FROM purchase_orders
        """
    )

    rows = cursor.fetchall()
    conn.close()

    return [dict(row) for row in rows]


def get_purchase_order_count() -> int:
    """
    Return total count of Purchase Orders in database.
    """
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM purchase_orders")
    count = cursor.fetchone()[0]
    conn.close()

    return count


def get_all_purchase_orders() -> List[Dict[str, Any]]:
    """
    Return all Purchase Orders sorted by newest order_date first.
    """
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT po_number, seller_name, buyer_name, amount, currency, order_date, order_id
        FROM purchase_orders
        ORDER BY order_date DESC
        """
    )

    rows = cursor.fetchall()
    conn.close()

    return [dict(row) for row in rows]