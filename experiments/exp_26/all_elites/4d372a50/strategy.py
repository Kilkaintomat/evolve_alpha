from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, CORR, RANK, REGBETA, DECAYLINEAR, TS_SUM

def get_parkinson_vol(high, low, window=60):
    # Calculate Parkinson volatility to capture range-based risk without intraday data needs
    log_range = (np.log(high) - np.log(low)) ** 2
    return np.sqrt(TS_SUM(log_range, window) / (4.0 * np.log(2.0) * window)) + 1e-9

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data into wide format for vectorised operations
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # 1. Decomposition: Capture overnight vs intraday components plus VWAP pressure
    overnight = (o / c.shift(1)) - 1.0
    intraday = (c / o) - 1.0
    vwap_pressure = (c / vwap) - 1.0 # Capture price-to-VWAP drift as a microstructure signal
    
    # 2. Momentum Signal Construction
    # Combine intraday drift, overnight mean reversion, and VWAP pressure for better alpha
    conviction = CORR(intraday, v, 20)
    raw_mom = (intraday - (overnight * 0.5) + vwap_pressure) * conviction

    # 3. Liquidity conditioning: Focus on most liquid names to ensure actionability
    amihud = (ret.abs() / (val + 1e-9)).rolling(20).median()
    liq_tilt = 1.0 / (1.0 + RANK(amihud))

    # 4. Smoothing: Single pass DECAYLINEAR to reduce churn without adding excess lag
    signal = DECAYLINEAR(raw_mom * liq_tilt, 120)
    
    # 5. Beta-neutralization: Use 252-day window for stability per requirements
    beta = REGBETA(ret, mkt, 252)
    neutral_alpha = signal - (beta.shift(1) * mkt)
    
    # 6. Volatility scaling: Cross-sectional ZSCORE of Parkinson Vol for consistent risk adj
    p_vol = get_parkinson_vol(h, l, 60)
    vol_gate = ZSCORE(p_vol) 
    final_alpha = neutral_alpha / (1.0 + vol_gate.abs())
    
    # Cross-sectional ZSCORE to ensure consistent ranking output
    return ZSCORE(final_alpha)