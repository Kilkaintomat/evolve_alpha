from __future__ import annotations

import pandas as pd
from helper import TS_MAX, TS_MIN, TS_MEAN, DECAYLINEAR, RANK


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack price and turnover data across the liquid cross-section
    h = panel["high"].unstack("secid")
    lo = panel["low"].unstack("secid")
    c = panel["close"].unstack("secid")
    turnover = panel["turnover"].unstack("secid")

    # Multi-scale stochastic channel position: 50-bar (1 week) and 150-bar (3 weeks)
    rsv_fast = (c - TS_MIN(lo, 50)) / (TS_MAX(h, 50) - TS_MIN(lo, 50) + 1e-12)
    rsv_slow = (c - TS_MIN(lo, 150)) / (TS_MAX(h, 150) - TS_MIN(lo, 150) + 1e-12)
    rsv_combo = 0.5 * rsv_fast + 0.5 * rsv_slow

    # Smooth channel noise to reduce turnover churn and increase autocorrelation
    rsv_smooth = DECAYLINEAR(rsv_combo, 5)

    # Volume liquidity confirmation: short-term turnover relative to medium-term baseline
    vol_ratio = TS_MEAN(turnover, 10) / (TS_MEAN(turnover, 50) + 1e-12)
    # Bound extreme turnover spikes smoothly
    vol_mod = vol_ratio.clip(lower=0.5, upper=2.0)

    # Combine volume-confirmed channel signal and apply cross-sectional ranking
    signal = rsv_smooth * vol_mod
    return RANK(signal)