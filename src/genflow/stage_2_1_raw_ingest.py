"""
Stage 2.1 — Raw Ingest
======================
Reads the *raw* source data based on the Network Intent, without parsing it yet.
- 2Pack: returns absolute paths to pretrain / finetune PCAP files (if they exist)
- TITAN: returns list of input paths (or in-memory strings if you already loaded)
- APT  : returns path (or in-memory rows) for flow logs

No feature extraction happens here — that is Stage 2.3 (Encoding).
"""

from __future__ import annotations
from pathlib import Path
from typing import Dict, Any
from .utils.logging_utils import get_logger

log = get_logger(__name__)

def _exists(p: str | Path) -> bool:
    try:
        return Path(p).exists()
    except Exception:
        return False

def run(ctx: Dict[str, Any]) -> Dict[str, Any]:
    ni = ctx["network_intent"]
    icfg = ni.get("input", {})
    use_case = ctx["use_case"]

    # -------------------
    # 2PACK (PCAP paths)
    # -------------------
    if use_case == "2pack":
        pretrain = icfg.get("location", "")
        finetune = (icfg.get("fine_tune") or {}).get("location", "")

        raw = {
            "pretrain_pcap": str(Path(pretrain)) if _exists(pretrain) else None,
            "finetune_pcap": str(Path(finetune)) if (_exists(finetune) and ctx.get("enable_finetune")) else None
        }
        if not raw["pretrain_pcap"]:
            log.warning("2Pack: pretraining PCAP not found — pipeline will still run (for debugging).")
        if ctx.get("enable_finetune") and not raw["finetune_pcap"]:
            log.warning("2Pack: fine-tune enabled but finetune PCAP not found — skipping FT.")
        return raw

    # -------------------
    # TITAN (domain lists)
    # -------------------
    if use_case == "titan":
        # At ingest we just gather file paths (or tiny mock data if nothing is present)
        benign = [s.get("location", "") for s in icfg.get("benign_datasets", [])]
        dga    = [s.get("location", "") for s in icfg.get("dga_datasets", [])]
        if not (benign or dga):
            log.warning("TITAN: no datasets listed — continuing with mock domains.")
        return {"benign_paths": benign, "dga_paths": dga}

    # -------------------
    # APT (flow logs)
    # -------------------
    if use_case == "apt":
        location = icfg.get("location", "")
        if not _exists(location):
            log.warning("APT: flow dataset not found — continuing with mock flow rows.")
        return {"flow_path": location}

    raise ValueError(f"Unsupported use_case: {use_case}")
