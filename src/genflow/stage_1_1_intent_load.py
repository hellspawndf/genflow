"""
Stage 1.1 — Load Intents
- Reads Network Intent (WHAT to generate)
- Reads AI Intent (HOW to generate)
- Validates minimal fields
- Injects automatic defaults (packet size etc.)
- Produces `ctx` (context dict) passed to next stages
"""

from __future__ import annotations
from pathlib import Path
from typing import Dict, Any

from .utils.load_json_or_jsonc import load_json_or_jsonc
from .utils.common import inject_defaults
from .utils.logging_utils import get_logger

log = get_logger(__name__)

def run(ctx: Dict[str, Any], *, network_intent_path: Path, ai_intent_path: Path) -> Dict[str, Any]:
    # 1) Load JSON/JSONC
    ni = load_json_or_jsonc(network_intent_path)
    ai = load_json_or_jsonc(ai_intent_path)

    # 2) Minimal validation and shaping
    use_case = ni.get("use_case", "").lower()
    if use_case not in {"2pack", "titan", "apt"}:
        raise ValueError("network_intent.use_case must be one of: 2pack | titan | apt")

    # 3) Build context (everything subsequent stages need)
    ctx = {
        "use_case": use_case,
        "network_intent": ni,
        "ai_intent": ai,
        # commonly accessed fields
        "volume": int(ni.get("volume", {}).get("count", 1000)),
        "output_dir": Path(ni.get("output", {}).get("output_dir", "outputs")).resolve(),
    }

    # Feature flag for 2Pack fine-tune: enabled if "fine_tune" present and not disabled
    input_cfg = ni.get("input", {})
    enable_finetune = bool(input_cfg.get("fine_tune")) and bool(input_cfg.get("enable_finetune", True))
    ctx["enable_finetune"] = enable_finetune

    # 4) Inject read-only defaults (packet size, flow length…)
    ctx = inject_defaults(ctx)

    log.info(f"Loaded intents. use_case={use_case!r}, volume.count={ctx['volume']}, finetune={enable_finetune}")
    return ctx
