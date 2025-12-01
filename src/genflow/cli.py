"""
cli.py — Orchestrator (entrypoint)
----------------------------------
Runs the 4-stage GenFlow pipeline by calling the sub-steps in order.

Usage (PowerShell):
    python -m src.genflow.cli `
        --network_intent configs\intent.network.2pack.json `
        --ai_intent configs\intent.ai.json
"""

from __future__ import annotations
import argparse
from pathlib import Path

from .stage_1_1_intent_load import run as s1_1
from .stage_1_2_io_prepare   import run as s1_2
from .stage_2_1_raw_ingest   import run as s2_1
from .stage_2_2_preprocessing import run as s2_2
from .stage_2_3_encoding     import run as s2_3
from .stage_3_1_feature_projection import run as s3_1
from .stage_3_2_generate     import run as s3_2
from .stage_4_1_decoding     import run as s4_1
from .stage_4_2_validation   import run as s4_2
from .stage_4_3_postprocessing import run as s4_3
from .stage_4_4_export       import run as s4_4
from .utils.logging_utils    import get_logger

log = get_logger(__name__)

def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="GenFlow Orchestrator")
    p.add_argument("--network_intent", required=True, help="Path to intent.network.*.json or .jsonc")
    p.add_argument("--ai_intent",       required=True, help="Path to intent.ai.json or .jsonc")
    return p.parse_args()

def main() -> None:
    args = _parse_args()
    ni_path = Path(args.network_intent)
    ai_path = Path(args.ai_intent)

    # Stage 1 — User Intent & IO
    ctx = s1_1({}, network_intent_path=ni_path, ai_intent_path=ai_path)  # 1.1
    ctx = s1_2(ctx)                                                      # 1.2

    # Stage 2 — Data Modeling & Representation
    raw = s2_1(ctx)                     # 2.1
    pre = s2_2(ctx, raw)                # 2.2
    enc = s2_3(ctx, pre)                # 2.3

    # Stage 3 — Adaptable Generative AI
    proj = s3_1(ctx, enc)               # 3.1
    gen  = s3_2(ctx, proj)              # 3.2

    # Stage 4 — Validation, Evaluation & Deployment
    artifacts = s4_1(ctx, gen)          # 4.1
    report    = s4_2(ctx, artifacts)    # 4.2
    final_set = s4_3(ctx, artifacts, report)  # 4.3
    s4_4(ctx, final_set, report)        # 4.4

    log.info("✅ GenFlow pipeline finished successfully.")

if __name__ == "__main__":
    main()
