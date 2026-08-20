from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, TS_MEAN, TS_SUM, RANK, SCALE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    """Alpha-optimized: Multi-factor momentum with liquidity and macro-regime conditioning."""
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-regime tilt: Sign of 60-day USDRUB trend
    # Captured as a multiplier to condition momentum direction to current FX regime
    usd_delta = (usdrub - usdrub.shift(60)) / (usdrub.shift(60) + 1e-9)
    macro_tilt = usd_delta.apply(lambda x: x.mask(x > 0, 1.0).mask(x <= 0, -1.0))

    # 2. Corwin-Schultz spread proxy: High/Low ratio relative to moving window
    # Captures microstructure noise; used later for penalty
    hl_ratio = (h / l).apply(lambda x: (x.rolling(2).apply(lambda y: (y[0] - y[1])**2)))
    spread_proxy = TS_MEAN(hl_ratio, 20)

    # 3. Momentum signal: Decay-weighted trend of adj_close
    # Smoothed with 40-bar horizon to reduce turnover compared to plain 30-bar slope
    mom = DECAYLINEAR(c, 40) / (c.shift(40) + 1e-9)

    # 4. Abnormal volume: Conviction indicator to scale momentum conviction
    # Ratio of current volume to 60-day median
    vol = panel['volume'].unstack('secid')
    abnormal_vol = vol / (TS_MEAN(vol, 60) + 1e-9)

    # 5. Final Factor formulation
    # Combined signal: Momentum * MacroTilt * AbnormalVol / SpreadPenalty
    # Penalizes illiquid spots while favoring strong-volume momentum during FX trends
    signal = (mom * macro_tilt * abnormal_vol) / (spread_proxy.clip(0.001, 1.0) + 1e-9)

    # Rank-standardize for cross-sectional performance
    return RANK(signal)