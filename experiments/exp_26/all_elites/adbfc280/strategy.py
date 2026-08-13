from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_SUM

# Helper to calculate Parkinson Volatility based on intraday range
def get_parkinson_vol(high, low, window=20):
    # Parkinson Volatility provides a more robust range-based volatility estimate
    log_range = (np.log(high) - np.log(low)) ** 2
    return np.sqrt(TS_SUM(log_range, window) / (4.0 * np.log(2.0) * window)) + 1e-9

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core primitives to gain cross-sectional access
    ret = panel['ret'].unstack('secid')
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # 1. Microstructure Pressure: Divergence of Price from VWAP
    # Captures intraday mean reversion potential, a signal that often persists longer than pure momentum
    pressure = (close - vwap) / (close + 1e-9)
    
    # 2. Institutional Conviction: Liquidity-weighted trend
    # Using a 120d DECAYLINEAR window to prioritize persistent, lower-turnover trends
    weighted_ret = ret * vol
    trend = DECAYLINEAR(weighted_ret, 120) / (DECAYLINEAR(vol, 120) + 1e-9)
    
    # 3. Cross-sectional Risk Scaling using ZSCORE-normalized Parkinson Volatility
    # Normalizing risk prevents the signal from being dominated by extreme volatility spikes
    asset_risk = get_parkinson_vol(h, l, 20)
    risk_gate = 1.0 / (1.0 + ZSCORE(asset_risk))
    
    # 4. Signal Synthesis: Combine microstructure pressure with liquidity trend
    # Ranking components to enforce cross-sectional uniformity
    raw_signal = (-RANK(pressure) + RANK(trend)) * risk_gate
    
    # 5. Final Normalization: ZSCORE enables stable B2-projection for beta-neutrality
    return ZSCORE(raw_signal)