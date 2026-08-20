from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional operations
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close_lag = close.shift(1)
    
    # Calculate overnight gap and daily return for volatility normalization
    gap = (open_p - close_lag) / close_lag
    day_ret = panel['ret'].unstack('secid')
    
    # Use 60-bar rolling standard deviation to normalize the gap signal
    # This mitigates volatility-driven noise in the overnight signal
    vol = TS_STD(day_ret, 60)
    raw_signal = gap / (vol + 1e-6)
    
    # Incorporate macro regime sensitivity by interacting with the 60-bar USDRUB trend
    # This filters for regimes where overnight gaps might be macro-driven
    usdrub = panel['usdrub'].groupby(level='begin').first()
    usdrub_trend = usdrub.pct_change(60).rolling(60).mean()
    
    # Combine the normalized gap with macro trend, signed to favor reversion
    # We use a negative correlation to capture the gap-reversal anomaly
    factor = -1.0 * raw_signal.mul(usdrub_trend.reindex(raw_signal.index), axis=0)
    
    # Smooth the resulting alpha to reduce signal turnover (target 60-bar persistence)
    # This aligns the churn rate with the execution constraints of the book
    smoothed_factor = EMA(factor, 60)
    
    # Return ZSCORE to ensure consistent cross-sectional ranking
    return ZSCORE(smoothed_factor)