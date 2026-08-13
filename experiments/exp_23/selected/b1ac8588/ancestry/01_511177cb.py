from __future__ import annotations
import pandas as pd
from helper import EMA, TS_MAX, TS_MIN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract basic price data for range calculation
    h = panel["high"].unstack("secid")
    lo = panel["low"].unstack("secid")
    c = panel["close"].unstack("secid")
    v = panel["volume"].unstack("secid")
    
    # Normalize price within the rolling 30-day high-low range to capture mean-reversion potential
    # Adding small epsilon to avoid division by zero during flat market periods
    hl_range = TS_MAX(h, 30) - TS_MIN(lo, 30)
    raw_oscillator = (c - TS_MIN(lo, 30)) / (hl_range + 1e-8)
    
    # Incorporate relative volume to weight the oscillator by liquidity,
    # capturing price-volume divergence (anomalous volume at price extremes)
    # Using a 20-day mean of volume for the normalization base
    volume_ratio = v / v.rolling(20, min_periods=10).mean()
    weighted_signal = raw_oscillator * volume_ratio
    
    # Apply EMA smoothing to reduce signal churn and transaction costs,
    # targeting the high turnover issues seen in raw signal variants.
    # Decay factor set to 0.1 for balanced information horizon.
    return EMA(weighted_signal, 20)