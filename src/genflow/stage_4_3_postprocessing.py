# src/genflow/stage_4_3_postprocessing.py
"""
Stage 4.3 - Post-processing (Use-case aware)

WHAT THIS DOES
--------------
This stage finalizes artifacts for different GenFlow use cases:

- 2PACK:
    * Input:  artifacts["packet_meta"]  (list of {"proto": str, "size": int})
      (If missing, it tries to reconstruct from the PCAP written by stage 4.1.)
    * Output: final_set = [{"proto": str, "size": int_capped_by_MSS}, ...]
    * Also records counts and MSS used into 'report["stage_4_3"]'.

- TITAN:
    * Input:  artifacts["generated_domains"]  (list[str]) OR a text file fallback.
      (If missing, it tries to read "generated_domains.txt" from the run dir.)
    * Output: final_set = [{"domain": str, "len": int, "valid": bool, "reason": str_or_None}, ...]
      Validation includes RFC-ish limits: label<=63, total<=253, basic syntax.
    * No MSS applied here (MSS is packet/TCP-specific; Titan emits strings).

- APT (stub):
    * Placeholder for your future flow/behavior outputs.

WHY THIS FILE EXISTS
--------------------
Each use case has different "things" to finalize. A single stage 4.3 with
UC branching keeps the pipeline shape consistent but adapts semantics.

HOW ctx / artifacts ARE EXPECTED
--------------------------------
- ctx["use_case"] -> "2pack" | "titan" | "apt"
- ctx["io"]["run_dir"] -> output directory of the active run
- ctx["network"]["mss_bytes"] (2Pack only) -> MSS cap (default 1460)
- artifacts may hold use-case specific fields created earlier stages.

SAFE BY DEFAULT
---------------
This stage:
- Never crashes on missing keys; it degrades gracefully and annotates report.
- Returns an empty list if nothing can be finalized.
"""

from __future__ import annotations
from pathlib import Path
from typing import Any, Dict, List, Optional
import re

# -----------------------------
# Shared helpers
# -----------------------------

def _run_dir(ctx: Dict[str, Any]) -> Path:
    return Path(ctx.get("io", {}).get("run_dir", "."))

def _stage_report(report: Dict[str, Any]) -> Dict[str, Any]:
    return report.setdefault("stage_4_3", {})

# -----------------------------
# 2PACK helpers (packets)
# -----------------------------

def _guess_pcap_path(ctx: Dict[str, Any], artifacts: Dict[str, Any]) -> Path:
    # Prefer explicit artifact path if present
    p = artifacts.get("pcap_path")
    if p:
        return Path(p)
    # Fallback to default filename in the run dir
    return _run_dir(ctx) / "synthetic_packets.pcap"

def _reconstruct_packet_meta_from_pcap(pcap_path: Path) -> List[Dict[str, Any]]:
    """
    Best-effort minimal reconstruction of [{proto, size}] from a PCAP file.
    Tries scapy first, falls back to dpkt, otherwise returns empty list.
    """
    meta: List[Dict[str, Any]] = []
    if not pcap_path.exists():
        return meta

    # Try scapy
    try:
        from scapy.utils import PcapReader
        from scapy.layers.inet import IP, TCP, UDP, ICMP
        from scapy.layers.inet6 import IPv6
        with PcapReader(str(pcap_path)) as reader:
            for pkt in reader:
                # size
                try:
                    size = len(bytes(pkt))
                except Exception:
                    size = int(getattr(pkt, "wirelen", 0)) or 0
                # proto detection (prefer DNS tag if present)
                proto = "UNK"
                if pkt.haslayer("DNS"):
                    proto = "DNS"
                elif pkt.haslayer(UDP):
                    proto = "UDP"
                elif pkt.haslayer(TCP):
                    proto = "TCP"
                elif pkt.haslayer(ICMP):
                    proto = "ICMP"
                elif pkt.haslayer(IP) or pkt.haslayer(IPv6):
                    proto = "IP"
                meta.append({"proto": proto, "size": int(size)})
        return meta
    except Exception:
        pass

    # Fallback: dpkt
    try:
        import dpkt  # type: ignore
        with pcap_path.open("rb") as f:
            reader = dpkt.pcap.Reader(f)
            for _ts, buf in reader:
                size = len(buf)
                proto = "UNK"
                try:
                    eth = dpkt.ethernet.Ethernet(buf)
                    ip = eth.data
                    # IPv4 protocol numbers: TCP=6, UDP=17, ICMP=1
                    pnum = getattr(ip, "p", None)
                    if pnum == 6:
                        proto = "TCP"
                    elif pnum == 17:
                        proto = "UDP"
                    elif pnum == 1:
                        proto = "ICMP"
                    elif pnum is not None:
                        proto = f"IP({pnum})"
                except Exception:
                    pass
                meta.append({"proto": proto, "size": int(size)})
        return meta
    except Exception:
        return meta  # empty

def _postprocess_2pack(ctx: Dict[str, Any], artifacts: Dict[str, Any], srep: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Normalize packet metadata and apply MSS capping.
    """
    # Ensure we have packet_meta
    packet_meta: List[Dict[str, Any]] = artifacts.get("packet_meta", [])
    if not packet_meta:
        pcap_path = _guess_pcap_path(ctx, artifacts)
        artifacts["pcap_path"] = str(pcap_path)
        packet_meta = _reconstruct_packet_meta_from_pcap(pcap_path)
        artifacts["packet_meta"] = packet_meta  # cache it for transparency

    if not packet_meta:
        srep["note"] = "2Pack: No packet_meta found or built; returning empty final_set."
        return []

    # MSS capping
    mss = int(ctx.get("network", {}).get("mss_bytes", 1460))
    final_set = [
        {
            "proto": str(p.get("proto", "UNK")),
            "size": int(min(max(int(p.get("size", 0)), 0), mss)),
        }
        for p in packet_meta
    ]

    # Report
    srep["use_case"] = "2pack"
    srep["input_count"] = len(packet_meta)
    srep["output_count"] = len(final_set)
    srep["mss_bytes"] = mss
    srep["pcap_path"] = artifacts.get("pcap_path")
    return final_set

# -----------------------------
# TITAN helpers (domains)
# -----------------------------

_DOMAIN_LABEL_RE = re.compile(r"^[A-Za-z0-9-]{1,63}$")

def _is_valid_domain(domain: str) -> (bool, Optional[str]):
    """
    Minimal, pragmatic domain validation:
    - Total length <= 253 (common practical limit)
    - Split by dots; each label 1..63 chars, alnum or '-'
    - Labels cannot start/end with '-'
    - Must have at least one dot and TLD label length >= 2
    Note: This is intentionally simple and ASCII-focused for clarity.
    """
    d = domain.strip().rstrip(".")  # normalize: no trailing dot for checks
    if not d or len(d) > 253:
        return False, "total_length_exceeded_or_empty"
    parts = d.split(".")
    if len(parts) < 2:
        return False, "need_at_least_one_dot"
    if len(parts[-1]) < 2:
        return False, "tld_too_short"
    for label in parts:
        if not _DOMAIN_LABEL_RE.match(label):
            return False, "label_syntax"
        if label[0] == "-" or label[-1] == "-":
            return False, "label_edge_dash"
    return True, None

def _load_domains_from_fallback(ctx: Dict[str, Any]) -> List[str]:
    """
    If artifacts["generated_domains"] is missing, try a simple text file
    'generated_domains.txt' in the run directory (one domain per line).
    """
    fallback = _run_dir(ctx) / "generated_domains.txt"
    if not fallback.exists():
        return []
    try:
        return [ln.strip() for ln in fallback.read_text(encoding="utf-8").splitlines() if ln.strip()]
    except Exception:
        return []

def _postprocess_titan(ctx: Dict[str, Any], artifacts: Dict[str, Any], srep: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Normalize generated domains into a structured 'domain_meta' list.
    """
    domains: List[str] = artifacts.get("generated_domains") or _load_domains_from_fallback(ctx)
    if not domains:
        srep["note"] = "Titan: No generated_domains found; returning empty final_set."
        srep["use_case"] = "titan"
        return []

    final_set: List[Dict[str, Any]] = []
    for d in domains:
        valid, reason = _is_valid_domain(d)
        final_set.append({
            "domain": d,
            "len": len(d),
            "valid": bool(valid),
            "reason": reason,  # None if valid
        })

    # Report
    srep["use_case"] = "titan"
    srep["input_count"] = len(domains)
    srep["output_count"] = len(final_set)
    # (Optional) You could also compute ratios, e.g., valid_rate
    srep["valid_count"] = sum(1 for x in final_set if x["valid"])
    return final_set

# -----------------------------
# APT stub (behaviors/flows)
# -----------------------------

def _postprocess_apt(ctx: Dict[str, Any], artifacts: Dict[str, Any], srep: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Placeholder. Define what an APT 'unit' is in your blueprint
    (e.g., a flow with 5-tuple + timing, or a tactic/technique step).
    Normalize it similarly to 2Pack/Titan so later evaluation is uniform.
    """
    srep["use_case"] = "apt"
    srep["note"] = "APT post-processing is not implemented yet."
    return []

# -----------------------------
# Entry point
# -----------------------------

def run(ctx: Dict[str, Any], artifacts: Dict[str, Any], report: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Use-case aware post-processing dispatcher.

    Returns a list named 'final_set' in a normalized, easy-to-inspect shape:
      - 2Pack: [{"proto": str, "size": int}, ...]
      - Titan: [{"domain": str, "len": int, "valid": bool, "reason": str|None}, ...]
      - APT:   [] (stub)
    """
    srep = _stage_report(report)
    uc = str(ctx.get("use_case", "")).lower().strip()

    if uc == "2pack":
        return _postprocess_2pack(ctx, artifacts, srep)
    elif uc == "titan":
        return _postprocess_titan(ctx, artifacts, srep)
    elif uc == "apt":
        return _postprocess_apt(ctx, artifacts, srep)
    else:
        srep["note"] = f"Unknown use case '{uc}'; no post-processing applied."
        return []
