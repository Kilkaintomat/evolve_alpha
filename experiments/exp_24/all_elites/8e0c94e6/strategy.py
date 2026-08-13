from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack inputs to wide format for cross-sectional processing
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Microstructure: VWAP pressure (divergence between price and execution benchmark)
    pressure = (c - vwap) / (vwap + 1e-9)

    # 2. Information Flow: Overnight vs Intraday gap
    # Captures return discrepancy between overnight sentiment and intraday price discovery
    prev_c = c.shift(1)
    overnight = (o / (prev_c + 1e-9)) - 1.0
    intraday = (c / (o + 1e-9)) - 1.0
    gap_signal = overnight - intraday

    # 3. Liquidity Conviction: Abnormal volume relative to 20d moving average
    vol_sma = v.rolling(20, min_periods=5).mean()
    abnormal_vol = v / (vol_sma + 1e-9)

    # 4. Volatility Normalization: Parkinson range volatility (20d)
    # Normalizes signal strength against local price friction levels
    range_vol = (np.log(h / (l + 1e-9))**2).rolling(20, min_periods=5).mean()
    
    # 5. Alpha Synthesis: Combine pressure, gap signal, and liquidity conviction
    # Multiplicative interaction ensures signal is active during periods of volume conviction
    raw_signal = ZSCORE(pressure + gap_signal) * ZSCORE(abnormal_vol)
    scaled_alpha = raw_signal / (range_vol + 1e-6)

    # 6. Smoothing: Reduced window (60d) to improve responsiveness vs inertia
    # 60 days strikes a balance between turnover control and signal decay
    smoothed = DECAYLINEAR(scaled_alpha, 60)

    # Return final ranking for long-only book construction
    return RANK(smoothed)