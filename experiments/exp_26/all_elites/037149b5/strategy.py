from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, CORR, RANK, REGBETA, WMA_CN, TS_SUM, TS_RANK

def get_parkinson_vol(high, low, window=60):
    # Parkinson Volatility provides range-based risk measure to replace TS_STD
    # Uses range squared to estimate volatility; more robust to intraday noise
    log_range = (np.log(high) - np.log(low)) ** 2
    return np.sqrt(TS_SUM(log_range, window) / (4.0 * np.log(2.0) * window)) + 1e-9

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for cross-sectional operations
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # 1. Decomposition: Capture overnight vs intraday components
    overnight = (o / c.shift(1)) - 1.0
    intraday = (c / o) - 1.0
    
    # 2. Add overnight reversal to momentum signal
    # Captures mean reversion of overnight gaps, a known anomaly
    conviction = CORR(intraday, v, 20)
    raw_mom = (intraday - (overnight * 0.5)) * conviction

    # 3. Liquidity conditioning: Focus on most liquid names to ensure actionability
    # Using Amihud measure to rank-tilt the momentum components
    amihud = (ret.abs() / (val + 1e-9)).rolling(20).median()
    liq_tilt = 1.0 / (1.0 + RANK(amihud))

    # 4. Smoothing: Reduce turnover using a single WMA to minimize lag
    # WMA_CN provides linear decay weights, balancing persistence and reactivity
    signal = WMA_CN(raw_mom * liq_tilt, 120)
    
    # 5. Beta-neutralization: Isolate idiosyncratic alpha
    # Use 250-bar window for stable beta estimation as per requirements
    beta = REGBETA(ret, mkt, 250)
    neutral_alpha = signal - (beta.shift(1) * mkt)
    
    # 6. Volatility-relative scaling: Using adaptive Parkinson Volatility
    # Cross-sectional ZSCORE to normalize risk across the universe
    p_vol = get_parkinson_vol(h, l, 60)
    final_alpha = neutral_alpha / (ZSCORE(p_vol) + 2.0).clip(0.1, 10.0)
    
    # Cross-sectional RANK to ensure consistent stationarity in output
    return RANK(final_alpha)