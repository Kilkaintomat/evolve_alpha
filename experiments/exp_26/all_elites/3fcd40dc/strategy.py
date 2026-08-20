from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, CORR, RANK, REGBETA, DECAYLINEAR, TS_SUM, TS_RANK

def get_parkinson_vol(high, low, window=60):
    # Parkinson Volatility provides range-based risk measure to replace standard deviation
    log_range = (np.log(high) - np.log(low)) ** 2
    return np.sqrt(TS_SUM(log_range, window) / (4.0 * np.log(2.0) * window)) + 1e-9

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional operations
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # 1. Decomposition: Capture overnight vs intraday momentum components
    overnight = (o / c.shift(1)) - 1.0
    intraday = (c / o) - 1.0
    
    # 2. Volume-trend correlation: Identify conviction-driven moves
    conviction = CORR(intraday, v, 20)
    # Combine intraday momentum with overnight-gap reversal (assuming mean reversion of gaps)
    raw_mom = (intraday - (0.5 * overnight)) * conviction

    # 3. Liquidity conditioning using median Amihud ratio and turnover volume
    # Penalize high impact names; prioritize top liquid names to reduce slippage
    amihud = (ret.abs() / (val + 1e-9)).rolling(20).median()
    liq_tilt = 1.0 / (1.0 + RANK(amihud))
    # Ensure we focus on liquid names using turnover median
    turnover_gate = RANK(panel['turnover'].unstack('secid').rolling(60).median())

    # 4. Long-window decay smoothing (120-bar) to reduce signal churn
    signal = DECAYLINEAR(raw_mom * liq_tilt * turnover_gate, 120)
    
    # 5. Beta-neutralization using 60-day regression to remove market exposure
    beta = REGBETA(ret, mkt, 60)
    neutral_alpha = signal - (beta.shift(1) * mkt)
    
    # 6. Volatility-relative scaling with shorter window for local adaptability
    # Parkinson Volatility scaled by 60-day rank to better prioritize low-vol regimes
    p_vol = get_parkinson_vol(h, l, 60)
    vol_gate = 1.0 / (1.0 + TS_RANK(p_vol, 60))
    final_alpha = neutral_alpha * vol_gate
    
    # Cross-sectional ZSCORE to ensure consistent ranking output
    return ZSCORE(final_alpha)