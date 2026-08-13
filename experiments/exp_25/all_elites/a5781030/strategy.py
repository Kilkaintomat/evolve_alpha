from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DELTA, TS_CORR, TS_RANK, TS_MEAN, DECAYLINEAR, ZSCORE, CORR
from seed_pools.ops import INDNEUTRALIZE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, volume, and sector context
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    sec = panel['sector'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')

    # 1. Price-Volume interplay: Multi-horizon decay trend to reduce turnover
    # Using 90-day decay keeps the ranking stable compared to short-window signals
    price_ret = c.pct_change(fill_method=None)
    pv_corr = DECAYLINEAR(CORR(price_ret, val, 60), 90)

    # 2. Sector-Neutralized Price-Open mix
    # Captured as in the parent, but now part of a continuous signal component
    mix = c * 0.60733 + o * (1 - 0.60733)
    t1 = INDNEUTRALIZE(mix, sec)

    # 3. Macro-regime conditioning: USDRUB trend
    # Provides exogenous context to differentiate the signal from generic momentum
    fx_trend = fx / fx.shift(60) - 1.0
    
    # 4. Construct continuous signal
    # Combining P-V correlation with sector-neutralized price movement
    # Scaled by FX regime to tilt the signal in different market environments
    signal = (RANK(pv_corr) + RANK(DELTA(t1, 1))) * RANK(fx_trend)

    # 5. Final normalization using ZSCORE
    # Cross-sectional ZSCORE ensures stability and unit variance, preventing outliers
    # from dominating the long-only book
    return ZSCORE(signal)