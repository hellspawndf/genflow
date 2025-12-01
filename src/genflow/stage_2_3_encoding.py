"""
Stage 2.3 — Encoding
====================
Turns preprocessed inputs into *numeric features* the generator can learn.

2Pack:
  - Reads PCAP(s) with Scapy
  - Extracts a compact 10D feature vector per packet (DNS/UDP/ICMP)
  - Normalizes column-wise to [-1, 1]
  - Returns arrays + min/max for later de-normalization

TITAN/APT:
  - Lightweight stubs so the pipeline runs; can be replaced later.
"""

from __future__ import annotations
from typing import Dict, Any, List, Tuple
from pathlib import Path
import numpy as np
from scapy.all import rdpcap, IP, UDP, ICMP, DNS
from .utils.logging_utils import get_logger

log = get_logger(__name__)

FEAT_DIM = 10  # feature length for 2Pack

def _extract_features_from_pcap(pcap_path: str, protocol_filter: List[str]) -> np.ndarray:
    if not pcap_path:
        return np.zeros((0, FEAT_DIM), dtype=np.float32)

    pkts = rdpcap(pcap_path)
    feats: List[List[float]] = []
    want_dns  = "DNS"  in protocol_filter
    want_udp  = "UDP"  in protocol_filter
    want_icmp = "ICMP" in protocol_filter

    for p in pkts:
        if not p.haslayer(IP):
            continue
        ttl = int(p[IP].ttl)
        ip_len = int(p[IP].len) if hasattr(p[IP], "len") and p[IP].len is not None else len(bytes(p))

        proto_id = 0
        udp_len = 0
        icmp_type = 0
        dns_qr = 0
        dns_opcode = 0
        dns_qdcount = 0
        qname_len = 0
        payload_len = max(0, len(bytes(p)) - len(bytes(p[IP])) + (p[IP].len or 0) - (len(bytes(p[IP])) if p[IP].len else 0))

        if p.haslayer(UDP) and (want_udp or want_dns):
            proto_id = 17  # UDP default
            udp_len = int(p[UDP].len or 0)

        if p.haslayer(ICMP) and want_icmp:
            proto_id = 1
            icmp_type = int(p[ICMP].type)

        if p.haslayer(DNS) and want_dns:
            proto_id = 53  # DNS mode
            d = p[DNS]
            dns_qr = int(d.qr or 0)
            dns_opcode = int(d.opcode or 0)
            dns_qdcount = int(d.qdcount or 0)
            try:
                qname_len = len(d.qd.qname.decode("utf-8", "ignore")) if d.qd and d.qd.qname else 0
            except Exception:
                qname_len = 0

        feats.append([
            proto_id, ttl, ip_len, udp_len, icmp_type,
            dns_qr, dns_opcode, dns_qdcount, qname_len, payload_len
        ])

    return np.asarray(feats, dtype=np.float32)

def _norm_minmax_sym(X: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    if X.size == 0:
        return X, np.zeros((FEAT_DIM,), np.float32), np.ones((FEAT_DIM,), np.float32)
    min_ = X.min(axis=0)
    max_ = X.max(axis=0)
    span = np.maximum(max_ - min_, 1e-6)
    X01 = (X - min_) / span
    Xsym = X01 * 2.0 - 1.0  # [-1,1]
    return Xsym.astype(np.float32), min_.astype(np.float32), max_.astype(np.float32)

def run(ctx: Dict[str, Any], pre: Dict[str, Any]) -> Dict[str, Any]:
    use_case = ctx["use_case"]

    # -------------------
    # 2PACK — build arrays
    # -------------------
    if use_case == "2pack":
        protos = pre.get("target_protocols") or ["DNS"]
        pcaps = pre.get("pcaps", {})
        pretrain_pcap = pcaps.get("pretrain_pcap")
        finetune_pcap = pcaps.get("finetune_pcap") if ctx.get("enable_finetune") else None

        X_pre = _extract_features_from_pcap(pretrain_pcap, protocol_filter=protos) if pretrain_pcap else np.zeros((0, FEAT_DIM), np.float32)
        X_ft  = _extract_features_from_pcap(finetune_pcap, protocol_filter=protos) if (ctx.get("enable_finetune") and finetune_pcap) else np.zeros((0, FEAT_DIM), np.float32)

        # Fit min/max on pretrain; normalize both sets with the same scaler
        Xn, min_, max_ = _norm_minmax_sym(X_pre) if X_pre.size else (X_pre, np.zeros(FEAT_DIM, np.float32), np.ones(FEAT_DIM, np.float32))
        Xn_ft, _, _ = _norm_minmax_sym(np.clip(X_ft, min_, max_)) if X_ft.size else (X_ft, min_, max_)

        log.info(f"2Pack encoding: pretrain={len(Xn)} samples, finetune={len(Xn_ft)} samples")

        return {
            "twopack": {
                "features_pre": Xn,               # np.ndarray [-1,1]
                "features_ft":  Xn_ft,            # np.ndarray [-1,1]
                "min_vec": min_, "max_vec": max_,
                "protocols": protos
            }
        }

    # -------------------
    # TITAN — placeholder encoding
    # -------------------
    if use_case == "titan":
        feats = [{"domain": "example.com", "len": 11, "vowels": 5}]
        return {"domain_features": feats}

    # -------------------
    # APT — placeholder encoding
    # -------------------
    if use_case == "apt":
        return {"flow_features": [{"src": 1, "dst": 2, "sport": 53, "dport": 53, "proto": "DNS"}]}

    raise ValueError("Unknown use_case in encoding")
