"""
Centralized Configuration Manager for IntelliRecon Platform.
Supports environment variables with production-ready fallback defaults.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file if present
load_dotenv()

# Base Project Directory
BASE_DIR = Path(__file__).resolve().parent

# Directory Paths
UPLOAD_DIR = BASE_DIR / "uploads"
LOG_DIR = BASE_DIR / "logs"
REF_DATA_DIR = BASE_DIR / "reference_data"

# Create directories if they do not exist
for directory in [UPLOAD_DIR, LOG_DIR, REF_DATA_DIR]:
    directory.mkdir(parents=True, exist_ok=True)

# Database Configurations
PO_DATABASE_PATH = str(REF_DATA_DIR / "purchase_orders.db")
AUDIT_DATABASE_PATH = str(REF_DATA_DIR / "audit_and_review.db")

# LLM / Agent Configurations (Groq)
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL_NAME = os.getenv("GROQ_MODEL_NAME", "llama-3.3-70b-versatile")
GROQ_TEMPERATURE = float(os.getenv("GROQ_TEMPERATURE", "0.1"))
GROQ_MAX_TOKENS = int(os.getenv("GROQ_MAX_TOKENS", "2048"))

# Validation Confidence & Decision Thresholds
CONFIDENCE_MATCHED_THRESHOLD = float(os.getenv("CONFIDENCE_MATCHED_THRESHOLD", "95.0"))
CONFIDENCE_PARTIAL_THRESHOLD = float(os.getenv("CONFIDENCE_PARTIAL_THRESHOLD", "80.0"))
CANDIDATE_PO_MIN_SCORE = float(os.getenv("CANDIDATE_PO_MIN_SCORE", "15.0"))

# Scoring Weights
WEIGHT_SELLER = 0.35
WEIGHT_AMOUNT = 0.35
WEIGHT_BUYER = 0.15
WEIGHT_CURRENCY = 0.10
WEIGHT_DATE = 0.05

# Logging Configuration
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_FILE_PATH = str(LOG_DIR / "app.log")

# App General Settings
APP_TITLE = "IntelliRecon - Enterprise AI Invoice Reconciliation Platform"
APP_ICON = "⚡"
PAGE_SIZE = 10
