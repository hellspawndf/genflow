"""
Stage 1.2 — I/O Preparation
- Creates timestamped output folders: outputs/<use_case>/<timestamp>_<runid>/
- Stores paths in ctx for later stages to use.
"""

from __future__ import annotations
from typing import Dict, Any
from .utils.common import init_run_dirs
from .utils.logging_utils import get_logger

log = get_logger(__name__)

def run(ctx: Dict[str, Any]) -> Dict[str, Any]:
    paths = init_run_dirs(ctx["output_dir"], ctx["use_case"])
    ctx["run_dir"] = paths.run_dir
    ctx["logs_dir"] = paths.logs_dir
    ctx["artifacts_dir"] = paths.artifacts_dir
    log.info(f"Prepared run directories at: {paths.run_dir}")
    return ctx
