from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    lo = panel['low'].unstack('secid')
    hi = panel['high'].unstack('secid')
    c = panel['close'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Calculate VWAP-based liquidity pressure proxy
    vwap = val / (vol + 1e-9)
    liquidity_pressure = vwap / adj_c
    
    # Parkinson volatility proxy to scale signal noise
    parkinson_vol = (hi / lo).rolling(60).mean()
    
    # Beta-residualization: compute trailing 250-bar beta
    ret = adj_c / SHIFT(adj_c, 1) - 1
    beta = REGBETA(ret, mkt_ret, 250)
    beta_neutral_ret = ret - beta.shift(1) * mkt_ret
    
    # Combine price-level reversal (using adj_close) with liquidity pressure
    # Signal is anchored to idiosyncratic returns to focus on alpha capture
    raw_signal = (beta_neutral_ret.rolling(60).min()) / (liquidity_pressure + 1e-6)
    
    # Normalize by volatility to reduce impact of outliers
    scaled_signal = raw_signal / (parkinson_vol + 1e-6)
    
    # Apply DECAYLINEAR to enforce persistence and reduce churn
    # 60-bar window aligns with execution horizon
    smoothed_signal = DECAYLINEAR(scaled_signal, 60)
    
    # Cross-sectional ZSCORE ensures stability for the long-only book
    return ZSCORE(smoothed_signal)