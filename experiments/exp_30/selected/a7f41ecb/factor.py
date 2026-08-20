from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking necessary price and volume metrics
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # Calculate components of reversal: overnight gap and intraday pressure
    # These capture microstructure inefficiencies that revert over time
    overnight_ret = (o / SHIFT(c, 1)) - 1
    intraday_pressure = (c / v) - 1
    
    # Base reversal signal combined with liquidity weighting
    # Filtering by ret/value prioritizes reversal in low-volume, noisy price moves
    raw_alpha = - (overnight_ret + intraday_pressure)
    liquidity_filter = (ret.abs() / val.replace(0, 1e-6))
    
    # Parkinson Volatility conditioning
    # High range vol indicates regime instability; penalize signals here to maintain robustness
    parkinson_vol = LOG(h / (l + 1e-9))**2
    conditioned_alpha = (raw_alpha * liquidity_filter) / (parkinson_vol + 1e-3)
    
    # Rank-transform before smoothing to ensure robust cross-sectional distribution
    # This prevents extreme outliers from dominating the signal
    ranked_alpha = ZSCORE(conditioned_alpha)
    
    # Reduced decay window (20 bars) to improve signal recency and lower turnover costs
    # This balances execution latency against the need for stable ranking
    smoothed_alpha = DECAYLINEAR(ranked_alpha, 20)
    
    # Final cross-sectional normalization
    return ZSCORE(smoothed_alpha)