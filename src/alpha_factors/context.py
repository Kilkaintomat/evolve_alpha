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


def build_context() -> pd.DataFrame:
    """Return the fitness-partition (begin, secid) panel for the candidate and validator."""
    from foundation.panel_loader import load_panel
    return load_panel(FITNESS_PARTITION, include_warmup=True)  # type: ignore[arg-type]
