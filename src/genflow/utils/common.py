"""
common.py — helpers shared by many stages.
"""

from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import hashlib
import os
import random
from typing import Dict, Any

DEFAULT_PACKET_SIZE = {
    "2pack": 1500,
    "titan": 512,
    "apt":   2048,
}
DEFAULT_MAX_FLOW_LEN = 5000

def now_stamp() -> str:
    """Human-friendly timestamp for folders and report names."""
    return datetime.now().strftime("%Y-%m-%d_%H-%M-%S")

def short_id(seed: int | None = None) -> str:
    """Short run id for folder uniqueness."""
    rnd = f"{random.random():.16f}".encode()
    return hashlib.sha1(rnd).hexdigest()[:6]

def ensure_dir(p: Path) -> Path:
    p.mkdir(parents=True, exist_ok=True)
    return p

def inject_defaults(ctx: Dict[str, Any]) -> Dict[str, Any]:
    """Insert read-only defaults based on use_case."""
    uc = ctx["use_case"]
    cons = ctx.setdefault("constraints", {})
    cons.setdefault("protocol_conformance", True)
    cons.setdefault("max_packet_size", DEFAULT_PACKET_SIZE.get(uc, 1500))
    if uc == "apt":
        cons.setdefault("max_flow_length", DEFAULT_MAX_FLOW_LEN)
    return ctx

@dataclass
class OutputPaths:
    run_dir: Path
    logs_dir: Path
    artifacts_dir: Path

def init_run_dirs(base_out: Path, use_case: str) -> OutputPaths:
    stamp = now_stamp()
    rid = short_id()
    run_dir = base_out / use_case / f"{stamp}_{rid}"
    logs_dir = run_dir / "logs"
    artifacts_dir = run_dir
    ensure_dir(logs_dir)
    return OutputPaths(run_dir=run_dir, logs_dir=logs_dir, artifacts_dir=artifacts_dir)
