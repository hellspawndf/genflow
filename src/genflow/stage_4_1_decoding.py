"""
Stage 4.1 — Decoding
====================
2Pack:
  - De-normalizes synthetic feature vectors using min/max
  - Reconstructs rough IP/UDP/DNS or ICMP packets with Scapy
  - Writes a PCAP to the run directory

TITAN/APT: pass-through of generated artifacts.
"""

from __future__ import annotations
from typing import Dict, Any
from pathlib import Path
import numpy as np
from scapy.all import IP, UDP, DNS, DNSQR, ICMP, Raw, PcapWriter
from .utils.logging_utils import get_logger

log = get_logger(__name__)

def _denorm_sym(X: np.ndarray, min_vec: np.ndarray, max_vec: np.ndarray) -> np.ndarray:
    X01 = (X + 1.0) * 0.5
    return (X01 * (max_vec - min_vec) + min_vec)

def _row_to_packet(row: np.ndarray) -> bytes:
    # Features:
    #  0 proto_id, 1 ttl, 2 ip_len, 3 udp_len, 4 icmp_type,
    #  5 dns_qr, 6 dns_opcode, 7 dns_qdcount, 8 qname_len, 9 payload_len
    proto_id   = int(round(row[0]))
    ttl        = int(max(1, min(255, round(row[1]))))
    ip_len     = int(max(28, round(row[2])))
    udp_len    = int(max(8,  round(row[3])))
    icmp_type  = int(max(0,  min(255, round(row[4]))))
    dns_qr     = int(row[5] > 0.5)
    dns_opcode = int(max(0,  min(15,  round(row[6]))))
    dns_qdcount= int(max(0,  min(5,   round(row[7]))))
    qname_len  = int(max(1,  min(60,  round(row[8]))))
    payload_len= int(max(0,  min(1400,round(row[9]))))

    src="10.0.0.10"; dst="8.8.8.8"

    if proto_id in (53, 17):
        qname = ("a"*max(1, qname_len)) + ".com"
        dns = DNS(qr=dns_qr, opcode=dns_opcode, qdcount=max(1, dns_qdcount),
                  qd=DNSQR(qname=qname))
        payload = Raw(b"x"*max(0, payload_len))
        pkt = IP(src=src, dst=dst, ttl=ttl)/UDP(sport=12345, dport=53)/dns/payload
        return bytes(pkt)

    if proto_id == 1:
        payload = Raw(b"x"*max(0, payload_len))
        pkt = IP(src=src, dst=dst, ttl=ttl)/ICMP(type=icmp_type)/payload
        return bytes(pkt)

    payload = Raw(b"x"*max(0, payload_len))
    pkt = IP(src=src, dst=dst, ttl=ttl)/UDP(sport=12345, dport=9999)/payload
    return bytes(pkt)

def run(ctx: Dict[str, Any], gen: Dict[str, Any]) -> Dict[str, Any]:
    use_case = ctx["use_case"]

    if use_case == "2pack":
        tw = gen["twopack_gen"]
        Xhat = tw["features_hat"]
        minv = tw["min_vec"]; maxv = tw["max_vec"]

        Xden = _denorm_sym(Xhat, minv, maxv)

        out_pcap = Path(ctx["run_dir"]) / "synthetic_packets.pcap"
        writer = PcapWriter(str(out_pcap), sync=True)
        n_ok = 0
        for r in Xden:
            try:
                writer.write(_row_to_packet(r))
                n_ok += 1
            except Exception:
                pass
        writer.close()
        log.info(f"2Pack decoding: wrote {n_ok}/{len(Xden)} packets to {out_pcap}")
        return {"pcap": str(out_pcap)}

    if use_case == "titan":
        return {"domains": gen.get("domains", [])}

    if use_case == "apt":
        return {"flows": gen.get("flows", [])}

    raise ValueError("Unknown use_case in decoding")
