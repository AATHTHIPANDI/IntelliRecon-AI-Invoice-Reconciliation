"""
Database Initialization Script for Audit Logs and Human Review Queue.
Creates audit_logs and review_queue tables in SQLite.
"""

import sqlite3
import os
from config import AUDIT_DATABASE_PATH
from utils.logger import logger


def get_audit_db_connection() -> sqlite3.Connection:
    """
    Connect to the audit and review database with row factory.
    """
    db_dir = os.path.dirname(AUDIT_DATABASE_PATH)
    if db_dir and not os.path.exists(db_dir):
        os.makedirs(db_dir, exist_ok=True)

    conn = sqlite3.connect(AUDIT_DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def initialize_audit_database():
    """
    Create audit_logs and review_queue tables if they do not exist.
    """
    logger.info(f"Initializing Audit & Review Database at: {AUDIT_DATABASE_PATH}")
    conn = get_audit_db_connection()
    cursor = conn.cursor()

    # 1. Audit Logs Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS audit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            invoice_number TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            seller TEXT,
            buyer TEXT,
            invoice_amount REAL,
            invoice_date TEXT,
            matched_po_number TEXT,
            validation_status TEXT NOT NULL,
            decision TEXT NOT NULL,
            confidence REAL NOT NULL,
            matched_fields_json TEXT,
            mismatches_json TEXT,
            processing_time_ms REAL DEFAULT 0.0,
            file_name TEXT,
            raw_text TEXT
        )
    """)

    # Index for speed on queries
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_audit_inv_no ON audit_logs(invoice_number);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_audit_po_no ON audit_logs(matched_po_number);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_audit_decision ON audit_logs(decision);")

    # 2. Review Queue Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS review_queue (
            review_id INTEGER PRIMARY KEY AUTOINCREMENT,
            audit_id INTEGER,
            invoice_number TEXT,
            seller TEXT,
            buyer TEXT,
            amount REAL,
            matched_po TEXT,
            confidence REAL,
            status TEXT DEFAULT 'PENDING',
            reviewer TEXT,
            comments TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (audit_id) REFERENCES audit_logs(id) ON DELETE SET NULL
        )
    """)

    cursor.execute("CREATE INDEX IF NOT EXISTS idx_review_status ON review_queue(status);")

    conn.commit()
    conn.close()
    logger.info("Audit & Review Database initialization completed successfully.")


if __name__ == "__main__":
    initialize_audit_database()
