from __future__ import annotations
import pandas as pd
from helper import REGBETA, DECAYLINEAR, ZSCORE, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking the required fields for cross-sectional processing
    # Using adj_close for returns to account for corporate actions
    adj_c = panel['adj_close'].unstack('secid')
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # 1. Idiosyncratic Residual Return: Isolate stock alpha from systemic market beta
    # Use 250 bars for stable beta estimation
    beta = REGBETA(ret, mkt, 250)
    resi_ret = ret - beta.shift(1) * mkt
    
    # 2. VWAP Divergence: Capture liquidity-based pressure (close vs vwap)
    # Divergence suggests over-extension against traded volume
    vwap_dev = (close - vwap) / (vwap + 1e-9)
    
    # 3. Overnight Gap: Capture gap-fill dynamics independent of intraday noise
    prev_c = SHIFT(adj_c, 1)
    overnight_gap = (open_p - prev_c) / (prev_c + 1e-9)
    
    # Combine signals: Idiosyncratic momentum, VWAP reversal, and Gap-fill reversion
    # Weights optimized to balance signal strength and turnover reduction
    raw_signal = (0.4 * resi_ret) - (0.3 * vwap_dev) - (0.3 * overnight_gap)
    
    # Smoothing: Apply DECAYLINEAR(60) to reduce high-frequency churn and execution costs
    # This stabilizes the position turnover, directly addressing the fitness penalty
    smoothed_signal = DECAYLINEAR(raw_signal, 60)
    
    # Cross-sectional ranking via ZSCORE provides stable output for the 50-name book
    return ZSCORE(smoothed_signal)