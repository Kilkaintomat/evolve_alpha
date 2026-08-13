from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional processing
    # c: close, o: open, h: high, l: low, v: volume
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    prev_c = c.shift(1)

    # 1. Trend Quality: Uses Parkinson volatility as a dampener
    # Dual-window vol ratio improves regime adaptability compared to static windows
    parkinson = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
    short_vol = EMA(parkinson, 21)
    long_vol = EMA(parkinson, 252)
    vol_dampener = (short_vol / (long_vol + 1e-9)).replace(0, np.nan)
    
    mom = (c - c.shift(21)) / (c.shift(21).replace(0, np.nan))
    trend_quality = RANK(mom) / (vol_dampener + 1e-9)

    # 2. Sentiment: Split into overnight gap and intraday reversal
    # Captures different microstructure friction profiles
    gap = RANK((o / prev_c) - 1.0)
    intraday_rev = -RANK((c / o) - 1.0)

    # 3. Liquidity/Volume conviction:
    # Using log-volume to dampen signal churn in small universes
    log_vol = np.log1p(v)
    rel_vol = log_vol / EMA(log_vol, 60).replace(0, np.nan)

    # 4. Composite Signal: Additive rank-based interaction
    # Using RANK ensures bounded distribution for stable summation
    raw_signal = RANK(trend_quality) + gap + intraday_rev + RANK(rel_vol)

    # 5. Final smoothing: Increased decay to 25 days to minimize signal turnover costs
    # This balances responsiveness with the persistence needed for lower churn
    return RANK(DECAYLINEAR(raw_signal, 25))