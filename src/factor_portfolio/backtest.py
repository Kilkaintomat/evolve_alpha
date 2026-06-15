"""Cross-sectional market-neutral long-short backtest (champion stage).

Reuses the locked foundation walk-forward and the same residualization as the evolution
scorer, both read from foundation.eval_protocol.EVAL_PROTOCOL. Forms a top-K long and
bottom-K short dollar-neutral book from the composite signal, applies the 3 bps cost model,
and evaluates the champion on the locked TEST partition.
"""
from __future__ import annotations

import pandas as pd


def run_long_short(
    signal: pd.DataFrame,
    panel: pd.DataFrame,
    *,
    k_frac: float = 0.2,
    commission_bps: float = 3.0,
) -> pd.Series:
    """Return the per-bar long-short portfolio return series, net of cost.

    Top k_frac of the composite score goes long, bottom k_frac short, equal weight per leg,
    dollar-neutral. Execution lag follows the signal_prev convention from the harness.
    """
    raise NotImplementedError("form the L/S book from ranked signal, apply lag and 3 bps cost")
