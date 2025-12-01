"""
Stage 2.2 — Pre-processing
==========================
Per-use-case light cleaning / pass-through to prepare for encoding.

For 2Pack we simply forward protocol selection and the PCAP references
(we keep parsing for Stage 2.3 so breakpoints are easier).
"""

from __future__ import annotations
from typing import Dict, Any, List
from .utils.logging_utils import get_logger

log = get_logger(__name__)

def run(ctx: Dict[str, Any], raw: Dict[str, Any]) -> Dict[str, Any]:
    ni = ctx["network_intent"]
    filters = (ni.get("input", {}).get("filters") or {})
    want_protocols: List[str] = filters.get("protocols", [])

    if ctx["use_case"] == "2pack":
        pre = {"target_protocols": want_protocols or ["DNS"], "pcaps": raw}
        log.info(f"2Pack pre-processing: forwarding PCAP refs; protocols={pre['target_protocols']}")
        return pre

    if ctx["use_case"] == "titan":
        pre = {"benign_paths": raw.get("benign_paths", []),
               "dga_paths": raw.get("dga_paths", [])}
        return pre

    if ctx["use_case"] == "apt":
        pre = {"flow_path": raw.get("flow_path", "")}
        return pre

    raise ValueError("Unknown use_case in preprocessing")
