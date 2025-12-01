"""
Stage 3.2 — Generation (TensorFlow backend)
-------------------------------------------
2Pack:
  - Initializes TwoPackGAN (TF)
  - Trains on pretrain features
  - Optionally fine-tunes on a small domain-specific set
  - Samples N synthetic feature vectors (still in [-1,1])

TITAN/APT: minimal stubs (unchanged).
"""

from __future__ import annotations
from typing import Dict, Any
import numpy as np
from .models.twopack_gan import TwoPackGAN, GANConfig
from .utils.logging_utils import get_logger

log = get_logger(__name__)

def run(ctx: Dict[str, Any], proj: Dict[str, Any]) -> Dict[str, Any]:
    n = ctx["volume"]
    use_case = ctx["use_case"]

    # -------------------
    # 2PACK — train & sample (TensorFlow)
    # -------------------
    if use_case == "2pack":
        enc = proj["twopack"]
        Xpre = enc["features_pre"]     # np.ndarray [-1,1]
        Xft  = enc["features_ft"]      # np.ndarray [-1,1]
        x_dim = Xpre.shape[1] if Xpre.size else enc["min_vec"].shape[0]

        aic = ctx["ai_intent"]
        # honor AI intent fields (TF-friendly)
        cfg = GANConfig(
            x_dim=x_dim,
            z_dim=int((aic.get("twopack") or {}).get("latent_dim", 32)),
            hidden=128,
            lr=float((aic.get("learning_rate") or (aic.get("twopack") or {}).get("learning_rate", 1e-4))),
            epochs=int(aic.get("epochs", (aic.get("twopack") or {}).get("epochs", 100))),
            batch_size=int(aic.get("batch_size", (aic.get("twopack") or {}).get("batch_size", 64))),
        )

        # Train from scratch
        model = TwoPackGAN(cfg)
        if Xpre.size:
            model.train(Xpre, epochs=cfg.epochs, batch_size=cfg.batch_size)

        # Optional fine-tune
        ft_enabled = bool(aic.get("fine_tune", False))
        ft_epochs  = int(aic.get("fine_tune_epochs", (aic.get("twopack") or {}).get("fine_tune_epochs", 20)))
        if ft_enabled and Xft.size:
            model.train(Xft, epochs=ft_epochs, batch_size=cfg.batch_size)

        # Generate samples
        sample_count = int((aic.get("twopack") or {}).get("sample_count", n))
        Xhat = model.sample(sample_count)

        return {
            "twopack_gen": {
                "features_hat": Xhat,
                "min_vec": enc["min_vec"],
                "max_vec": enc["max_vec"],
                "protocols": enc["protocols"]
            }
        }

    # -------------------
    # TITAN/APT stubs
    # -------------------
    if use_case == "titan":
        return {"domains": [f"fake{i}.com" for i in range(n)]}
    if use_case == "apt":
        return {"flows": [{"src_sum":10,"dst_sum":20,"sport":53,"dport":53,"stage":"beacon"} for _ in range(n)]}

    raise ValueError("Unknown use_case in generation")
