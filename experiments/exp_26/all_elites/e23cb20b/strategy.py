from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, ZSCORE, TS_SUM

# Helper to calculate Parkinson Volatility for dynamic risk scaling
def get_parkinson_vol(high, low, window=20):
    # Captures range-based risk over rolling windows to better identify high-volatility regimes
    log_range = (np.log(high) - np.log(low)) ** 2
    return np.sqrt(TS_SUM(log_range, window) / (4.0 * np.log(2.0) * window)) + 1e-9

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core primitives
    ret = panel['ret'].unstack('secid')
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # 1. Microstructure Pressure: Divergence of Price from VWAP
    # Measures intraday mean-reversion potential; RANK keeps it cross-sectionally robust
    pressure = (close - vwap) / (close + 1e-9)
    
    # 2. Institutional Conviction: Log-Vol-weighted trend
    # Using ZSCORE(log(vol)) prevents volume spikes from distorting trend strength
    # Increased window to 120d to reduce turnover and increase signal persistence
    conviction = ZSCORE(np.log(vol + 1.0))
    weighted_ret = ret * conviction
    trend = DECAYLINEAR(weighted_ret, 120)
    
    # 3. Cross-sectional Risk Scaling using Parkinson Volatility
    # ZSCORE of vol helps standardize volatility impact across the cross-section
    asset_risk = get_parkinson_vol(h, l, 20)
    risk_gate = 1.0 / (1.0 + ZSCORE(asset_risk))
    
    # 4. Signal Synthesis: Combine components with risk-gate
    # Capturing the inverse relationship between intraday divergence and trend persistence
    raw_signal = (-RANK(pressure) + RANK(trend)) * risk_gate
    
    # 5. Final Normalization
    # ZSCORE ensures stable cross-sectional positioning for beta-neutral projection
    return ZSCORE(raw_signal)