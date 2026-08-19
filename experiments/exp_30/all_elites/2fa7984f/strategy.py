from __future__ import annotations
import pandas as pd
from helper import EMA, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices for intraday microstructure components
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close_lag = close.shift(1)
    
    # Calculate overnight gap (sentiment proxy) and intraday return
    gap = (open_p - close_lag) / close_lag
    day_move = (close - open_p) / open_p
    
    # Macro-tilt: interaction with USDRUB trend (60-bar) to filter FX shocks
    # Use .groupby(level='begin') to access the cross-sectional uniform USDRUB series
    usdrub = panel['usdrub'].groupby(level='begin').first()
    usdrub_trend = usdrub.rolling(60).mean().pct_change(20)
    
    # Volatility normalization for the denominator to prevent extreme signal spikes
    # ZSCORE(TS_STD) ensures we measure relative volatility across the cross-section
    vol_norm = ZSCORE(TS_STD(day_move, 20) + 1e-6)
    
    # Signal construction: Combine gap/vol-norm interaction with the macro-tilt
    # We multiply by the trend to align the signal direction with the macro regime
    raw_signal = (gap / (vol_norm.abs() + 1e-6)).mul(usdrub_trend, axis=0)
    
    # Apply 60-bar EMA to improve signal persistence and significantly reduce turnover
    # A longer window is necessary to filter microstructure noise and enforce stability
    smoothed_factor = EMA(raw_signal, 60)
    
    # Final cross-sectional ZSCORE to ensure stability in long-only rankings
    return ZSCORE(smoothed_factor)