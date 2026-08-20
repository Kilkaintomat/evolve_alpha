from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, TS_CORR, TS_STD, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for daily processing
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # 1. Idiosyncratic Momentum: Beta-residualized returns isolate firm-specific alpha
    # Shortened beta window to 120 days for regime sensitivity
    beta = REGBETA(ret, mkt_ret, 120)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. Dynamic Volatility Dampener: Compare recent vol to history
    # A ratio of 20-day vs 252-day log-range Parkinson vol penalizes sudden spikes
    log_range = np.log(h / (l + 1e-9))
    p_vol_short = log_range.rolling(20).mean()
    p_vol_long = log_range.rolling(252).mean()
    vol_dampener = 1.0 / (1.0 + p_vol_short / (p_vol_long + 1e-9))
    
    # 3. Microstructure Interactions: Lead-Lag and Volume-Price correlation
    # CORR(ret, mkt_ret.shift(1), 20) captures lead-lag diffusion
    # CORR(ret, vol, 20) captures microstructure intent
    lead_lag = TS_CORR(ret, mkt_ret.shift(1), 20)
    vol_price_corr = TS_CORR(ret, vol, 20)
    
    # 4. Integrate Mechanism: Combine components with vol-dampening
    # resid_ret * lead_lag * vol_price_corr creates a diversified alpha signal
    raw_signal = resid_ret * vol_dampener * (lead_lag + vol_price_corr)
    
    # 5. Smoothing: Reduced EMA span (30) to capture alpha faster
    # Lower span improves recency ICIR and signaling speed
    smoothed_signal = EMA(raw_signal, span=30)
    
    # Return RANK to ensure cross-sectional stationarity and stability
    return RANK(smoothed_signal)