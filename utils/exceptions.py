"""
Centralized Custom Exception Hierarchy for IntelliRecon.
Provides domain-specific exceptions and error rendering utilities for Streamlit.
"""

import streamlit as st


class IntelliReconBaseException(Exception):
    """Base exception for all IntelliRecon platform errors."""
    def __init__(self, message: str, details: str = None):
        super().__init__(message)
        self.message = message
        self.details = details or ""


class InvoiceParseException(IntelliReconBaseException):
    """Raised when document parsing or OCR fails to extract raw text."""
    pass


class ExtractorException(IntelliReconBaseException):
    """Raised when AI extraction LLM fails to parse structured JSON."""
    pass


class ValidationException(IntelliReconBaseException):
    """Raised when validation logic encounters errors."""
    pass


class DecisionException(IntelliReconBaseException):
    """Raised when decision agent rules encounter issues."""
    pass


class DatabaseException(IntelliReconBaseException):
    """Raised when database connection, query, or transaction fails."""
    pass


class LoggerException(IntelliReconBaseException):
    """Raised when audit logging fails."""
    pass


def render_exception_ui(exc: Exception, title: str = "System Error"):
    """
    Render a user-friendly error card in Streamlit.
    """
    if isinstance(exc, IntelliReconBaseException):
        st.error(f"**{title}**: {exc.message}")
        if exc.details:
            with st.expander("🔍 Exception Details", expanded=False):
                st.code(exc.details, language="text")
    else:
        st.error(f"**{title}**: {str(exc)}")
        with st.expander("🔍 Traceback Details", expanded=False):
            import traceback
            st.code(traceback.format_exc(), language="python")
