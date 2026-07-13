"""Context builder: load the panel once and hand it to entrypoint and validate.

Its presence flips the problem to contextual, so gigaevo runs build_context() once per candidate
and passes the returned panel to both entrypoint(panel) and validate(panel, result). Per report
Table 5 the evolution fitness runs on TRAIN only; VAL is reserved for the Stage-2 statistical
selection and TEST stays locked behind ALPHA_PARTITION. Set ALPHA_FITNESS_PARTITION=train_val to
reproduce pre-2026-07 runs (exp_1) that scored fitness on train+val.
"""
from __future__ import annotations

import os

import pandas as pd

FITNESS_PARTITION = os.environ.get("ALPHA_FITNESS_PARTITION", "train")
# Registered deviation 2026-07-09 (exp_11): cut the fitness panel at this date so the
# fitness span can end mid-partition (e.g. train_val sliced to <= 2021-12-31, leaving
# 2022-2023 unseen for the stage-2 gates). Empty string = no cut (legacy behavior).
# Evidence: experiments/exp_9/diagnostics/recency_span_preflight.json — recency-RankICIR
# through 2021 predicts 2022-2023 factor quality at rho +0.585 vs +0.14 through 2019.
FITNESS_END = os.environ.get("ALPHA_FITNESS_END", "").strip()


def build_context() -> pd.DataFrame:
    """Return the fitness-partition (begin, secid) panel for the candidate and validator."""
    from foundation.panel_loader import load_panel
    panel = load_panel(FITNESS_PARTITION, include_warmup=True)  # type: ignore[arg-type]
    if FITNESS_END:
        panel = panel[panel.index.get_level_values("begin") <= pd.Timestamp(FITNESS_END)]
    return panel
