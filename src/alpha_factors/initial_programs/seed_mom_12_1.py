"""Seed factor: 12-1 cross-sectional momentum.

The LLM mutates the body of entrypoint. The harness feeds a prefix-only bar panel and
collects the returned cross-sectional factor for the last bar. One of the starting
MAP-Elites population members (slow-decay momentum family).
"""
from __future__ import annotations

import pandas as pd

from helper import RANK


def entrypoint(panel: pd.DataFrame) -> pd.Series:
    """Return a continuous factor per secid for the last bar of *panel*.

    Momentum over the lookback, ranked cross-sectionally. Offsets count bars of the working
    horizon; on a daily resample these are the classic 12-1 month windows.
    """
    px = panel["close"].unstack("secid")
    mom = px.iloc[-21] / px.iloc[-252] - 1.0
    return RANK(mom)
