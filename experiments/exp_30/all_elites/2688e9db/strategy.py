from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking columns to wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    
    # Parkinson Volatility: captures intraday range as a proxy for microstructure risk
    # Scaled by log(h/l)^2 to reflect daily price discovery intensity
    vol_parkinson = (LOG(h / l)) ** 2
    
    # Liquidity Pressure: difference between closing price and VWAP
    # A positive value suggests closing at a premium to average liquidity
    pressure = (c / vw) - 1.0
    
    # Volume-weighted signal to identify abnormal liquidity events
    # We divide by volume relative to recent average to normalize by liquidity depth
    volume_norm = v / v.rolling(60).median()
    raw_signal = pressure * volume_norm
    
    # Scale by volatility-inverse to favor high-conviction, low-noise price discovery
    # Volatility acts as a penalty, ensuring we only trade stable signals
    signal_scaled = raw_signal / (vol_parkinson.rolling(20).mean() + 1e-6)
    
    # Use DECAYLINEAR (60 bars) to enforce lower signal turnover and smoother alpha
    # This mitigates high-churn execution costs observed in previous variants
    smoothed_alpha = DECAYLINEAR(signal_scaled, 60)
    
    return smoothed_alpha