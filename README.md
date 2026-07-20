# ⚡ IntelliRecon - Enterprise AI Invoice Reconciliation Platform

IntelliRecon is an enterprise-grade, multi-stage AI platform designed to automate invoice data extraction, Purchase Order (PO) matching, discrepancy validation, decision routing, human audit queues, and executive reporting.

---

## 🌟 Key Features

- **Document Parsing & OCR**: Supports digital PDFs, scanned PDF documents (via OCR), PNG, JPG, and JPEG images.
- **AI Extraction Agent**: Groq LLM integration structured with Pydantic for high-accuracy schema parsing.
- **PO Matcher & Candidate Scoring**: Direct PO lookup (Workflow 1) and Candidate Fuzzy Scoring (Workflow 2).
- **Automated Decision Agent**: Applies deterministic business decision rules (`APPROVED`, `REVIEW_REQUIRED`, `REJECTED`).
- **Immutable Audit Logger**: Every processed invoice produces an immutable audit record in SQLite.
- **Human Review Queue**: Interactive review dashboard for verifying partial matches, writing comments, and approving, rejecting, or escalating cases.
- **Executive Analytics Dashboard**: Built with Plotly to visualize decision distribution, monthly processing volume, vendor breakdown, and score histograms.
- **Global Search**: Filter and search through historical invoice records by invoice #, PO #, seller, buyer, or decision.
- **Executive Reports Generator**: Download customizable audit reports in **CSV**, **Excel (.xlsx)**, and **PDF** formats.
- **Batch Processing**: Supports multi-file uploads and `.ZIP` archive extraction with async thread-pool execution and live progress updates.

---

## 🏗️ Architecture Pipeline

```
[ Invoice Upload / ZIP ] ──► [ Parsers (PDF / OCR) ] ──► [ Groq Extractor Agent ]
                                                                   │
                                                                   ▼
[ Audit Logger DB ] ◄── [ Decision Agent ] ◄── [ Validator Agent ] ◄── [ PO Reference DB ]
        │
 (If REVIEW_REQUIRED)
        │
        ▼
[ Human Review Queue ] ──► [ Executive Analytics Dashboard & PDF/Excel/CSV Exports ]
```

---

## 🛠️ Project Structure

```
IntelliRecon/
├── agents/
│   ├── extractor_agent.py      # Groq AI Invoice Extractor
│   ├── validator_agent.py      # Field Matching & Confidence Scoring
│   └── decision_agent.py       # Automated Operational Decision Rules
├── database/
│   ├── database.py             # Purchase Orders DB DAO
│   ├── init_db.py              # Purchase Orders DB Initializer & Seed
│   ├── audit_db.py             # Audit Logger DB DAO
│   ├── review_db.py            # Human Review Queue DB DAO
│   └── init_audit_db.py        # Audit & Review Schema Initializer
├── models/
│   ├── schemas.py              # Extracted Invoice Pydantic Schema
│   ├── validator_schema.py     # Validation Result & Field Match Schemas
│   └── decision_schema.py      # Decision Result & Decision Status Schemas
├── pages/
│   ├── upload.py               # Single & Multi-File ZIP Upload UI
│   ├── review_queue.py         # Human Review Queue UI
│   ├── dashboard.py            # Executive Plotly Analytics Dashboard
│   ├── search.py               # Global Search & Audit Explorer
│   ├── reports.py              # CSV/Excel/PDF Report Download UI
│   └── settings.py             # System Settings, Config & Logs UI
├── parsers/
│   ├── pdf_parser.py           # PyPDF / pdfplumber parser
│   ├── ocr_parser.py           # Tesseract / PIL image OCR
│   └── scanned_pdf_parser.py   # pdf2image + OCR parser
├── services/
│   ├── pipeline.py             # Single & Async Batch Pipeline Service
│   └── report_generator.py     # CSV, Excel, and PDF Exporter
├── utils/
│   ├── matcher.py              # Exact & Tolerance Field Comparators
│   ├── confidence.py           # Weighted Confidence Calculator
│   ├── scoring.py              # Candidate PO Scoring & Ranking
│   ├── exceptions.py           # Centralized Custom Exception Hierarchy
│   └── logger.py               # Dual Console & File Enterprise Logger
├── reference_data/             # SQLite DB files
├── uploads/                    # Processing directory
├── logs/                       # Application execution logs
├── app.py                      # Streamlit Main Landing Page & Nav Hub
├── config.py                   # Centralized Configuration Manager
├── test_suite.py               # Comprehensive Unit & Integration Tests
├── Dockerfile                  # Containerization Dockerfile
└── docker-compose.yml          # Container Orchestration Specification
```

---

## 🚀 Getting Started

### Prerequisites

- Python 3.9+
- Tesseract OCR (Optional for scanned image text extraction)
- Groq API Key (Optional; fallback mock mode active if missing)

### Installation

1. Clone the repository:
   ```bash
   git clone https://github.com/your-org/IntelliRecon.git
   cd IntelliRecon
   ```

2. Create virtual environment:
   ```bash
   python -m venv venv
   # On Windows:
   venv\Scripts\activate
   # On Linux/macOS:
   source venv/bin/activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Set environment variables (Optional):
   Create a `.env` file from `.env.example`:
   ```bash
   GROQ_API_KEY=your_groq_api_key_here
   ```

5. Run the Streamlit Application:
   ```bash
   streamlit run app.py
   ```

---

## 🧪 Running Tests

Execute the comprehensive unit and integration test suite:

```bash
python test_suite.py
```

---

## 🐳 Docker Deployment

Build and launch containerized application with Docker Compose:

```bash
docker-compose up --build -d
```

Access the application at `http://localhost:8501`.
