from __future__ import annotations
import pandas as pd
import numpy as np
from helper import IMAX, TS_STD, SMA_CN, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')

    # 1. Persistent 120-day trend-efficiency core
    # Measures the presence of consistent upward pressure over longer horizons
    price_eff = IMAX(h, 120) / 120.0

    # 2. Microstructure-aware signal: range-to-volume reversal
    # Captures liquidity shocks where price range relative to volume suggests exhaustion
    # This adds a faster horizon to the 120-day persistent trend component
    micro_reversal = (h - l) / (v + 1e-6)
    
    # 3. Combined Signal: Trend Efficiency modulated by microstructure exhaustion
    # We subtract the reversal component to play mean-reversion on liquidity shocks
    raw_signal = price_eff - RANK(micro_reversal)

    # 4. Regime Normalization
    # Divide by 120-day return volatility to ensure the signal is scaled by risk
    # This helps stabilize performance across different market regimes
    vol = TS_STD(c.pct_change(1), 120)
    
    # Return final scaled factor cross-sectionally
    return raw_signal / (vol + 1e-9)