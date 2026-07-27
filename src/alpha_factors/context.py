"""Context builder: load the panel once and hand it to entrypoint and validate.

Its presence flips the problem to contextual, so gigaevo runs build_context() once per candidate
and passes the returned panel to both entrypoint(panel) and validate(panel, result). Under the
2026-07-23 scheme the FIT span is 2014-2021: the fitness loads train_val (train+val parquet, TEST
still locked) and cuts it at 2021-12-31, leaving VAL 2022-2023 unseen for the stage-2 gates and
the combiner race. Set ALPHA_FITNESS_END="" to score on the whole train+val (pre-2026-07 behavior).
"""
from __future__ import annotations

import os

import pandas as pd

# FIT span default (2026-07-23): train+val parquet, cut at 2021-12-31 -> 2014-2021. train_val is
# required (not "train") because the 2020-2021 FIT years physically live in the val parquet, which
# still splits at 2020-01-01 on disk. TEST stays locked (train_val excludes it).
FITNESS_PARTITION = os.environ.get("ALPHA_FITNESS_PARTITION", "train_val")
# Cut the fitness panel here so the FIT span ends mid-parquet (train_val sliced to <= 2021-12-31,
# leaving 2022-2023 for the gates). Empty string = no cut (score on the whole train+val).
# Evidence: experiments/exp_9/diagnostics/recency_span_preflight.json — recency-RankICIR through
# 2021 predicts 2022-2023 factor quality at rho +0.585 vs +0.14 through 2019.
FITNESS_END = os.environ.get("ALPHA_FITNESS_END", "2021-12-31").strip()


def build_context() -> pd.DataFrame:
    """Return the fitness-partition (begin, secid) panel for the candidate and validator."""
    from foundation.panel_loader import load_panel
    panel = load_panel(FITNESS_PARTITION, include_warmup=True)  # type: ignore[arg-type]
    if FITNESS_END:
        cut = pd.Timestamp(FITNESS_END)
        panel = panel[panel.index.get_level_values("begin") <= cut]
        # Strict fit/unseen window separation (2026-07-24): the evolution loop and the LLM
        # must NEVER see a bar past the fit window — the selection (VAL 2022-2023) and the
        # holdout (TEST 2024+) are evaluated only by the separate offline stage scripts. A
        # misconfigured partition or a future FITNESS_END would silently feed those unseen
        # bars into the fitness; fail loud instead of leaking them.
        max_begin = panel.index.get_level_values("begin").max()
        if pd.notna(max_begin) and max_begin > cut:
            raise AssertionError(
                f"fit panel leaks past the fit window: max begin {max_begin} > {cut}")
    return panel
