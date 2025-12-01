"""
Stage 4.4 — Export
Writes final artifacts and the validation report into the run directory.

Output examples:
- 2Pack:  synthetic_packets.csv  + pcap.placeholder
- TITAN:  generated_domains.csv
- APT:    apt_campaigns.csv
-        validation_report.json  (all cases)
"""

from __future__ import annotations
import csv
import json
from pathlib import Path
from typing import Dict, Any
from .utils.logging_utils import get_logger

log = get_logger(__name__)

def _write_json(path: Path, obj: Any) -> None:
    path.write_text(json.dumps(obj, indent=2), encoding="utf-8")

def run(ctx: Dict[str, Any], final_set: Dict[str, Any], report: Dict[str, Any]) -> None:
    run_dir: Path = ctx["run_dir"]
    uc = ctx["use_case"]

    if uc == "2pack":
        # CSV with packet meta (easy to debug)
        out_csv = run_dir / "synthetic_packets.csv"
        with out_csv.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=["proto", "size"])
            w.writeheader()
            w.writerows(final_set["packet_meta"])

        # Placeholder .pcap file (not a real pcap; only for pipeline completeness)
        (run_dir / "synthetic_packets.pcap.placeholder").write_text(
            "This is a placeholder. Wire real 2Pack PCAP writer here.",
            encoding="utf-8"
        )

    elif uc == "titan":
        out_csv = run_dir / "generated_domains.csv"
        with out_csv.open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["domain"])
            for d in final_set["domains"]:
                w.writerow([d])

    elif uc == "apt":
        out_csv = run_dir / "apt_campaigns.csv"
        with out_csv.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=["src_sum", "dst_sum", "sport", "dport", "stage"])
            w.writeheader()
            w.writerows(final_set["flows"])

    # Write validation report (all cases)
    _write_json(run_dir / "validation_report.json", report)

    log.info(f"Export complete. Files saved in: {run_dir}")
