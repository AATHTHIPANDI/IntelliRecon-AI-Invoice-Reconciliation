# 🏛️ IntelliRecon Architecture & Design Specification

## System Overview

IntelliRecon is built following Clean Architecture principles, ensuring complete separation of concerns between presentation layers (Streamlit UI), domain logic (Agents & Validation rules), database persistence DAOs, and parser/service utilities.

---

## 🔁 Pipeline Sequence Diagram

```mermaid
sequenceDiagram
    autonumber
    actor User as User / Auditor
    participant UI as Streamlit UI (pages/upload.py)
    participant Pipe as Pipeline Service (services/pipeline.py)
    participant Parser as PDF / OCR Parsers
    participant Extractor as Groq AI Extractor Agent
    participant Validator as Validator Agent
    participant Decision as Decision Agent
    participant AuditDB as Audit Logger DB
    participant ReviewDB as Human Review Queue DB

    User->>UI: Upload Invoice (PDF / Image / ZIP)
    UI->>Pipe: process_single_document(file_path)
    Pipe->>Parser: Extract raw text
    Parser-->>Pipe: Return raw text
    Pipe->>Extractor: extract_invoice(raw_text)
    Extractor-->>Pipe: Return InvoiceSchema
    Pipe->>Validator: validate_invoice(invoice)
    Validator-->>Pipe: Return ValidationResult
    Pipe->>Decision: make_decision(validation_result)
    Decision-->>Pipe: Return DecisionResult
    Pipe->>AuditDB: save_audit_record(...)
    AuditDB-->>Pipe: Audit ID
    alt Decision == REVIEW_REQUIRED
        Pipe->>ReviewDB: add_to_review_queue(...)
        ReviewDB-->>Pipe: Review ID
    end
    Pipe-->>UI: Complete Execution Payload
    UI-->>User: Render Metrics, Tables & Decision Badges
```

---

## 📊 Component & Module Responsibilities

| Module | Location | Primary Responsibilities |
| :--- | :--- | :--- |
| **Pydantic Models** | `models/` | Type validation and contracts for Invoice (`schemas.py`), Validation (`validator_schema.py`), and Decisions (`decision_schema.py`). |
| **Document Parsers** | `parsers/` | Raw text extraction from digital PDFs, scanned PDFs (OCR), and image formats (`.png`, `.jpg`, `.jpeg`). |
| **Groq Extractor Agent** | `agents/extractor_agent.py` | LLM prompt engineering to parse unstructured document text into structured JSON matching `InvoiceSchema`. |
| **Validator Agent** | `agents/validator_agent.py` | Direct PO matching (Workflow 1) & candidate ranking (Workflow 2). Field comparisons via `matcher.py` & weighted confidence via `confidence.py`. |
| **Decision Agent** | `agents/decision_agent.py` | Pure deterministic business rules converting `ValidationResult` status and confidence into actionable `DecisionStatus` (`APPROVED`, `REVIEW_REQUIRED`, `REJECTED`). |
| **Audit Logger DB** | `database/audit_db.py` | Thread-safe SQLite persistence for immutable audit logs with filterable query interface. |
| **Review Queue DB** | `database/review_db.py` | State management for human review workflow (`PENDING`, `APPROVED`, `REJECTED`, `ESCALATED`). |
| **Pipeline Service** | `services/pipeline.py` | Synchronous single-document and async multi-threaded batch/ZIP execution engine. |
| **Report Exporter** | `services/report_generator.py` | Generates executive downloadable reports in CSV, Excel (`.xlsx`), and PDF formats. |
