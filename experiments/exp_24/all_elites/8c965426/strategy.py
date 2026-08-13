from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, ZSCORE, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs for cross-sectional operations
    c = panel['adj_close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Microstructure: VWAP divergence (mean-reversion of price pressure)
    # Comparison of current price to VWAP captures immediate price discovery stress
    price_pressure = (c - vw) / (c + 1e-9)

    # 2. Reversal: Short-term return reversal
    # Use a 5-day window for mean-reversion, capturing transient price shocks
    reversal = -1.0 * ret.rolling(5).mean()

    # 3. Risk Normalization: Parkinson volatility
    # Use (high-low)^2 over 20 bars to normalize the alpha signal by intraday risk
    parkinson_vol = ((h - l) / (c + 1e-9))**2
    vol_norm = parkinson_vol.rolling(20).mean() + 1e-9

    # 4. Integrate signals: Combine pressure and reversal with vol-scaling
    # Standardize via ZSCORE to prevent single-signal dominance
    combined_signal = (ZSCORE(price_pressure) + ZSCORE(reversal)) / vol_norm

    # 5. Return cross-sectional ranking
    # Rank ensures neutral long-only exposure per bar
    return RANK(combined_signal)