from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking columns for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # Overnight gap return (previous close to open)
    # Captures overnight sentiment adjustment
    overnight_ret = (o / SHIFT(c, 1)) - 1
    
    # Intraday momentum (open to current close)
    # Captures intraday trend dynamics
    intraday_ret = (c / o) - 1
    
    # Pressure relative to VWAP (liquidity-based reversal)
    # Normalizing by VWAP captures if price is disconnected from volume-weighted fair value
    pressure = (c / v) - 1
    
    # Raw alpha: combine reversal components
    # Negating to bet on reversal
    raw_alpha = - (overnight_ret + intraday_ret + pressure)
    
    # Conditioning factor: Scale by rolling median turnover to penalize illiquid regimes
    # This ensures higher confidence in signals where participation is high
    liquidity_weight = turnover.rolling(60).median()
    
    # Apply linear decay (60 bars) to enforce signal persistence and lower churn
    # DECAYLINEAR is more robust than EMA for smoothing over trend regimes
    smoothed_alpha = DECAYLINEAR(raw_alpha * liquidity_weight, 60)
    
    # Final cross-sectional normalization ensures stable ranking independent of scale
    return ZSCORE(smoothed_alpha)