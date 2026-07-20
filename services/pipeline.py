"""
End-to-End Invoice Processing Pipeline for IntelliRecon.
Orchestrates: Parser -> Extractor -> Validator -> Decision Agent -> Audit Logger -> Review Queue.
Supports both synchronous single-file processing and async multi-file batch execution.
"""

import os
import time
import zipfile
import tempfile
import asyncio
from concurrent.futures import ThreadPoolExecutor
from typing import Dict, Any, List, Optional

from parsers.pdf_parser import extract_text_from_pdf
from parsers.ocr_parser import extract_text_from_image
from parsers.scanned_pdf_parser import extract_text_from_scanned_pdf
from agents.extractor_agent import extract_invoice
from agents.validator_agent import validate_invoice
from agents.decision_agent import make_decision
from database.audit_db import save_audit_record
from database.review_db import add_to_review_queue
from models.decision_schema import DecisionStatus
from utils.exceptions import InvoiceParseException, ExtractorException, ValidationException, DecisionException
from utils.logger import logger


def process_single_document(file_path: str, original_filename: Optional[str] = None) -> Dict[str, Any]:
    """
    Execute full pipeline for a single document.

    Pipeline Steps:
    ---------------
    1. Parser: Extract raw text from PDF or Image (OCR fallback for scanned PDFs).
    2. Extractor Agent: Extract structured InvoiceSchema.
    3. Validator Agent: Validate invoice against Purchase Order DB -> ValidationResult.
    4. Decision Agent: Apply business decision rules -> DecisionResult.
    5. Audit Logger: Save immutable record in audit_logs DB.
    6. Review Queue: If Decision == REVIEW_REQUIRED, insert record in review_queue DB.

    Args:
        file_path (str): Local file path.
        original_filename (Optional[str]): Original uploaded file name.

    Returns:
        Dict[str, Any]: Complete execution result dict containing all intermediate and final outputs.
    """
    start_time = time.time()
    file_name = original_filename or os.path.basename(file_path)
    extension = os.path.splitext(file_path)[1].lower()

    logger.info(f"Starting pipeline execution for file: '{file_name}'")

    # Step 1: Parse Document Text
    try:
        if extension == ".pdf":
            raw_text = extract_text_from_pdf(file_path)
            if not raw_text.strip():
                logger.info(f"No text layer in PDF '{file_name}', using OCR scanned parser.")
                raw_text = extract_text_from_scanned_pdf(file_path)
        elif extension in [".png", ".jpg", ".jpeg", ".bmp", ".tiff"]:
            raw_text = extract_text_from_image(file_path)
        else:
            raise InvoiceParseException(f"Unsupported file format '{extension}'. Expected PDF or Image.")
    except Exception as exc:
        logger.error(f"Parsing failed for '{file_name}': {exc}")
        raise InvoiceParseException(f"Document parsing failed for '{file_name}': {str(exc)}")

    if not raw_text or not raw_text.strip():
        logger.warning(f"Empty raw text extracted from file '{file_name}'.")

    # Step 2: Groq AI Extraction Agent
    try:
        extraction_out = extract_invoice(raw_text)
        invoice = extraction_out.get("invoice")
    except Exception as exc:
        logger.error(f"Extraction agent failed for '{file_name}': {exc}")
        raise ExtractorException(f"AI Extraction failed: {str(exc)}")

    # Step 3: Validator Agent
    try:
        validation_result = validate_invoice(invoice)
    except Exception as exc:
        logger.error(f"Validation failed for '{file_name}': {exc}")
        raise ValidationException(f"Validator agent error: {str(exc)}")

    # Step 4: Decision Agent
    try:
        decision_result = make_decision(validation_result)
    except Exception as exc:
        logger.error(f"Decision agent failed for '{file_name}': {exc}")
        raise DecisionException(f"Decision agent error: {str(exc)}")

    processing_time_ms = round((time.time() - start_time) * 1000, 2)

    # Step 5: Audit Logger
    audit_id = save_audit_record(
        invoice=invoice,
        validation=validation_result,
        decision=decision_result,
        processing_time_ms=processing_time_ms,
        file_name=file_name,
        raw_text=raw_text
    )

    # Step 6: Review Queue Routing
    review_id = None
    if decision_result.decision == DecisionStatus.REVIEW_REQUIRED:
        review_id = add_to_review_queue(
            audit_id=audit_id,
            invoice=invoice,
            validation=validation_result,
            decision=decision_result
        )

    logger.info(
        f"Pipeline completed for '{file_name}' in {processing_time_ms}ms. "
        f"Decision: {decision_result.decision.value}, Audit ID: #{audit_id}"
    )

    return {
        "status": "SUCCESS",
        "file_name": file_name,
        "audit_id": audit_id,
        "review_id": review_id,
        "invoice": invoice,
        "validation": validation_result,
        "decision": decision_result,
        "raw_text": raw_text,
        "processing_time_ms": processing_time_ms
    }


def process_batch_documents(file_paths: List[str], max_workers: int = 4) -> List[Dict[str, Any]]:
    """
    Process multiple documents concurrently using a thread pool.

    Args:
        file_paths (List[str]): List of absolute file paths to process.
        max_workers (int): Maximum worker threads.

    Returns:
        List[Dict[str, Any]]: List of execution output results.
    """
    logger.info(f"Starting batch processing of {len(file_paths)} documents.")
    results = []

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {executor.submit(process_single_document, fp): fp for fp in file_paths}
        for future in futures:
            fp = futures[future]
            try:
                res = future.result()
                results.append(res)
            except Exception as exc:
                file_name = os.path.basename(fp)
                logger.error(f"Batch item failed for '{file_name}': {exc}")
                results.append({
                    "status": "FAILED",
                    "file_name": file_name,
                    "error": str(exc)
                })

    return results


def extract_zip_and_process(zip_path: str) -> List[Dict[str, Any]]:
    """
    Extract ZIP file containing invoices (PDFs/Images) and run batch pipeline.
    """
    valid_extensions = {".pdf", ".png", ".jpg", ".jpeg", ".bmp", ".tiff"}
    extracted_files = []

    temp_dir = tempfile.mkdtemp(prefix="intellirecon_zip_")

    with zipfile.ZipFile(zip_path, 'r') as zip_ref:
        zip_ref.extractall(temp_dir)

    for root, _, files in os.walk(temp_dir):
        for f in files:
            ext = os.path.splitext(f)[1].lower()
            if ext in valid_extensions and not f.startswith("."):
                extracted_files.append(os.path.join(root, f))

    if not extracted_files:
        logger.warning(f"No valid invoice documents found inside ZIP: {zip_path}")
        return []

    return process_batch_documents(extracted_files)
