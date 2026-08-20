from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, ZSCORE, TS_SUM

# Helper to calculate Parkinson Volatility
def get_parkinson_vol(high, low, window=20):
    # Captures range-based risk over a 20d window to improve robustness against transient noise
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
    # Captures intraday mean reversion pressure instead of crowded momentum
    pressure = (close - vwap) / (close + 1e-9)
    
    # 2. Institutional Conviction: Liquidity-weighted trend
    # Using DECAYLINEAR(60) reduces turnover and increases signal persistence relative to EMA
    weighted_ret = ret * vol
    trend = DECAYLINEAR(weighted_ret, 60) / (DECAYLINEAR(vol, 60) + 1e-9)
    
    # 3. Cross-sectional Risk Scaling using Parkinson Volatility
    # Scales signals by inverse individual stock risk to stabilize the cross-section
    asset_risk = get_parkinson_vol(h, l, 20)
    risk_gate = 1.0 / (1.0 + asset_risk)
    
    # 4. Signal Synthesis: Combine components with risk-gate
    # Rebalance to favor microstructure pressure and trend
    raw_signal = (-RANK(pressure) + RANK(trend)) * risk_gate
    
    # 5. Final Normalization
    # ZSCORE keeps the factor cross-sectionally stable for B2 projection
    return ZSCORE(raw_signal)