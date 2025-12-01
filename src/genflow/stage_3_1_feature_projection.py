"""
Stage 3.1 — Feature Projection
Optional step. Here we just pass-through to keep it simple.
"""

from __future__ import annotations
from typing import Dict, Any
from .utils.logging_utils import get_logger

log = get_logger(__name__)

def run(ctx: Dict[str, Any], enc: Dict[str, Any]) -> Dict[str, Any]:
    log.info("Feature projection: passthrough in this MVP.")
    return enc
