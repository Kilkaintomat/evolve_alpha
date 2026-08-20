from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, CORR, RANK, REGBETA, DECAYLINEAR, TS_SUM, TS_RANK

def get_parkinson_vol(high, low, window=60):
    # Parkinson Volatility providing range-based risk measure to replace TS_STD
    log_range = (np.log(high) - np.log(low)) ** 2
    return np.sqrt(TS_SUM(log_range, window) / (4.0 * np.log(2.0) * window)) + 1e-9

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives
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
    amihud = (ret.abs() / (val + 1e-9)).rolling(20).median()
    liq_tilt = 1.0 / (1.0 + RANK(amihud))

    # 4. Hierarchical Smoothing: Reduce turnover using cascaded decay
    # First pass filters noise, second pass stabilizes rank
    base_signal = DECAYLINEAR(raw_mom * liq_tilt, 60)
    signal = DECAYLINEAR(base_signal, 60)
    
    # 5. Beta-neutralization: Isolate idiosyncratic alpha
    beta = REGBETA(ret, mkt, 60)
    neutral_alpha = signal - (beta.shift(1) * mkt)
    
    # 6. Volatility-relative scaling: Using adaptive Parkinson Volatility
    # Window set to 90 to adapt to local volatility regimes
    p_vol = get_parkinson_vol(h, l, 60)
    vol_gate = 1.0 / (1.0 + TS_RANK(p_vol, 90))
    final_alpha = neutral_alpha * vol_gate
    
    # Cross-sectional ZSCORE to ensure consistent ranking output
    return ZSCORE(final_alpha)