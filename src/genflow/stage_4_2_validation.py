"""
Stage 4.2 — Validation & Evaluation
===================================
Early, lightweight metrics so you can prove the pipeline and set breakpoints.

2Pack:
  - Reports MTU, protocol conformance proxy, and where to find the PCAP
  - (You can extend this to compute JSD/EMD vs. real traffic distributions)

TITAN/APT: simple counts for now.
"""

from __future__ import annotations
from typing import Dict, Any
from .utils.logging_utils import get_logger

log = get_logger(__name__)

def run(ctx: Dict[str, Any], artifacts: Dict[str, Any]) -> Dict[str, Any]:
    use_case = ctx["use_case"]
    report: Dict[str, Any] = {"use_case": use_case, "status": "validated", "metrics": {}}

    if use_case == "2pack":
        cons = ctx.get("constraints", {})
        mtu  = int(cons.get("max_packet_size", 1500))
        metrics = {
            "pcap_path": artifacts.get("pcap", "<missing>"),
            "mtu": mtu,
            "protocol_compliance": "decoder-constrained (proxy)",  # upgrade with full RFC checks later
        }
        report["metrics"] = metrics
        return report

    if use_case == "titan":
        report["metrics"] = {"count": len(artifacts.get("domains", []))}
        return report

    if use_case == "apt":
        report["metrics"] = {"count": len(artifacts.get("flows", []))}
        return report

    raise ValueError("Unknown use_case in validation")
