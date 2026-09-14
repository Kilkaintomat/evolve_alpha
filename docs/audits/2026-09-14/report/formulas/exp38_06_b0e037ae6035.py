from __future__ import annotations

import numpy as np
import pandas as pd
from helper import *


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack standard hourly bar OHLCV series
    c = panel["close"].unstack("secid")
    o = panel["open"].unstack("secid")
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")

    # 10 hourly bars corresponds to a 1-day trailing lag
    pc = SHIFT(c, 10)
    po = SHIFT(o, 10)
    pl = SHIFT(l, 10)

    # Normalize price spreads by close price to avoid nominal price scale distortion
    num = 16.0 * (c - pc + (c - o) * 0.5 + pc - po) / c

    # True-range style denominator terms, normalized by price
    d1 = (ABS(h - pl) + ABS(pc - po) * 0.25) / c
    d2 = (ABS(l - pc) + ABS(h - pc) * 0.5 + ABS(pc - po) * 0.25) / c
    d3 = (ABS(h - pc) + ABS(l - pc) * 0.5 + ABS(pc - po) * 0.25) / c

    # Conditional true range logic consistent with GTJA #137
    cond1 = (ABS(l - pc) > ABS(h - pl)) & (ABS(l - pc) > ABS(h - pc))
    cond2 = (ABS(h - pc) > ABS(l - pc)) & (ABS(h - pc) > ABS(h - pl))

    denom = d1.where(~cond1, d2).where(~cond2, d3)
    # Add a small epsilon to avoid division by zero
    raw_signal = (num / (denom + 1e-7)) * GREATER(ABS(h - pc), ABS(l - pc))

    # Cross-sectional rank on each bar to enforce balanced uniform distribution
    ranked = RANK(raw_signal)

    # Smooth over 5 bars (half-day EMA) to dampen turnover while preserving responsiveness
    return EMA(ranked, 5)