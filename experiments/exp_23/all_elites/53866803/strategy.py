from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, TS_MEAN, SIGN, DELTA, TS_MAX, TS_MIN, RANK, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking input variables for cross-sectional processing
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # 1. Microstructure signal: Price vs VWAP deviation
    pressure = c / (vwap + 1e-9) - 1.0
    
    # 2. Volatility regime: Filter signal intensity based on ZSCORE of volatility
    # This protects against high-volatility regimes where signal-to-noise is low
    vol_30 = TS_STD(c.pct_change(), 30)
    vol_regime = 1.0 / (1.0 + ZSCORE(vol_30))
    
    # 3. Liquidity/Conviction: Relative volume compared to 30-bar mean
    adv30 = TS_MEAN(vol, 30)
    conviction = (vol / (adv30 + 1e-9))
    
    # 4. Alpha synthesis: Rank-based interaction ensures cross-sectional robustness
    # We combine pressure, conviction, and volatility regime, then smooth
    raw_alpha = RANK(pressure) * RANK(conviction) * vol_regime
    smoothed_alpha = EMA(raw_alpha, 30)
    
    # 5. Tail-risk management: ZSCORE of the final alpha to ensure stability
    # Final cross-sectional normalization provides a balanced long-only book
    return ZSCORE(smoothed_alpha)