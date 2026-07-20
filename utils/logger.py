"""
Enterprise Logging Module for IntelliRecon.
Provides structured logging to console and persistent log file.
"""

import sys
import logging
from config import LOG_FILE_PATH, LOG_LEVEL


def get_logger(name: str = "IntelliRecon") -> logging.Logger:
    """
    Get or configure a logger instance with dual output (File + Console).
    """
    logger = logging.getLogger(name)

    if not logger.handlers:
        logger.setLevel(getattr(logging, LOG_LEVEL.upper(), logging.INFO))

        # Formatter
        formatter = logging.Formatter(
            fmt="%(asctime)s [%(levelname)s] [%(name)s] %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S"
        )

        # File Handler
        try:
            file_handler = logging.FileHandler(LOG_FILE_PATH, encoding="utf-8")
            file_handler.setFormatter(formatter)
            file_handler.setLevel(logging.INFO)
            logger.addHandler(file_handler)
        except Exception as err:
            print(f"Warning: Failed to setup file logger: {err}", file=sys.stderr)

        # Console Handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setFormatter(formatter)
        console_handler.setLevel(logging.INFO)
        logger.addHandler(console_handler)

    return logger


# Default logger instance
logger = get_logger()
