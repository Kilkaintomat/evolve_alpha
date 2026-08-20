from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # 1. Overnight gap reversal: mean reversion of the open relative to previous close
    # Using a negative sign to capture the reversal effect
    overnight_gap = -((o / SHIFT(adj_c, 1)) - 1)
    
    # 2. Intraday price pressure: deviation of close from VWAP
    # Suggests liquidity exhaustion at the end of the day
    intraday_pressure = -((c / (vwap + 1e-9)) - 1)
    
    # 3. Volatility scaling: Parkinson volatility using 60-bar lookback
    # This stabilizes the signal intensity against high-volatility regimes
    parkinson_vol = LOG(h / (l + 1e-9)) ** 2
    vol_scaler = 1.0 / (parkinson_vol.rolling(60).mean() + 1e-6)
    
    # 4. Combined signal: blend the two reversal mechanisms, scaled by volatility
    # Using equal weighting initially to capture both microstructure anomalies
    raw_alpha = (overnight_gap + intraday_pressure) * vol_scaler
    
    # 5. Smoothing: Apply 50-bar DECAYLINEAR to enforce persistence
    # Longer horizon reduces turnover costs while capturing consistent alpha
    smoothed_alpha = DECAYLINEAR(raw_alpha, 50)
    
    # 6. Final cross-sectional normalization for stable ranking
    return ZSCORE(smoothed_alpha)