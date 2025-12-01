"""
logging_utils.py — unified logging for all stages.
"""

import logging
import os

def get_logger(name: str) -> logging.Logger:
    level = os.getenv("GENFLOW_LOGLEVEL", "INFO").upper()
    logging.basicConfig(
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        datefmt="%H:%M:%S",
        level=getattr(logging, level, logging.INFO),
    )
    return logging.getLogger(name)
