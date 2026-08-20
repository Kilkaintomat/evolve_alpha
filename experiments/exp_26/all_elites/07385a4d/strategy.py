from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, CORR, RANK, REGBETA, DECAYLINEAR, TS_SUM, TS_RANK

def get_parkinson_vol(high, low, window=60):
    # Range-based volatility avoids noise inherent in close-to-close metrics
    log_range = (np.log(high) - np.log(low)) ** 2
    return np.sqrt(TS_SUM(log_range, window) / (4.0 * np.log(2.0) * window)) + 1e-9

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking input primitives
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # 1. Overnight vs Intraday Decomposition
    # Captures non-trading session information drift separately
    overnight = (o / c.shift(1)) - 1.0
    intraday = (c / o) - 1.0
    
    # 2. Conviction Mechanism: Volume-weighted lead-lag
    # Using volume correlation as a filter for price direction reliability
    conviction = CORR(intraday, v, 20)
    raw_mom = (intraday - (0.5 * overnight)) * conviction

    # 3. Liquidity conditioning via Amihud estimation
    # Filters out names with high price-impact to ensure signal tradability
    amihud = (ret.abs() / (val + 1e-9)).rolling(20).median()
    liq_tilt = 1.0 / (1.0 + RANK(amihud))

    # 4. Smoothing via long-term decay
    # Extended window reduces turnover and regularizer impact
    signal = DECAYLINEAR(raw_mom * liq_tilt, 150)
    
    # 5. Beta-neutralization
    # Removes systemic market beta to isolate stock-specific micro-alpha
    beta = REGBETA(ret, mkt, 60)
    neutral_alpha = signal - (beta.shift(1) * mkt)
    
    # 6. Adaptive Volatility Scaling
    # Parkinson Volatility adjusted for recent regime (90-day rank) 
    # forces the model to respond to current risk, improving Martin Recency
    p_vol = get_parkinson_vol(h, l, 60)
    vol_gate = 1.0 / (1.0 + TS_RANK(p_vol, 90))
    final_alpha = neutral_alpha * vol_gate
    
    # Standardize result cross-sectionally for stable ranking
    return ZSCORE(final_alpha)