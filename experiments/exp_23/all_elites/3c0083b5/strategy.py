from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, SCALE, TS_ARGMAX, REGBETA, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core market data for signal construction
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # Price range normalization to prevent division by zero in volatile sessions
    rng = (h - lo).replace(0.0, np.nan)
    
    # Microstructure pressure: capture relative price-range positioning weighted by volume
    pressure = (((c - lo) - (h - c)) / rng) * v
    
    # Amihud liquidity adjustment: dampen signal where absolute returns are high relative to value traded
    # This filters out noise-driven price swings that don't reflect genuine conviction
    amihud = abs(ret) / (val.replace(0, np.nan) + 1e-6)
    amihud_rank = RANK(amihud)
    
    # Combine pressure with structural trend components (60-day horizon)
    trend_comp = 2.0 * SCALE(RANK(pressure)) - SCALE(RANK(60 - TS_ARGMAX(c, 60)))
    raw_signal = (0.0 - trend_comp) / (amihud_rank + 0.1)
    
    # Beta-neutralize using responsive 60-day window to better isolate idiosyncratic alpha
    # This helps in adapting to fast-moving market linkage changes
    beta = REGBETA(raw_signal, mkt, 60)
    resid_signal = raw_signal - beta.shift(1) * mkt
    
    # Decay smoothing to reduce excessive churn while maintaining signal currency
    # 20-day window provides sufficient noise reduction for long-only book
    final_signal = DECAYLINEAR(resid_signal, 20)
    
    return RANK(final_signal)