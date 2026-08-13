from __future__ import annotations
import pandas as pd
from helper import EMA, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primary liquidity and price data
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    # Macro context to provide non-momentum signal source
    usdrub = panel['usdrub'].unstack('secid')
    # Calculate liquidity-based price pressure: deviation from VWAP
    # High relative price to VWAP indicates excess demand or liquidity exhaustion
    pressure = (c - v) / c
    # Integrate macro-trend to modulate the factor signal
    # Using 60-day trend of USDRUB to condition the pressure signal
    macro_trend = usdrub / SHIFT(usdrub, 60)
    # Combine pressure with macro context
    raw_signal = pressure * macro_trend
    # Apply heavy EWMA smoothing to reduce signal turnover (halflife 60)
    # This addresses the high turnover regularizer identified in parent analysis
    return EMA(raw_signal, 60)