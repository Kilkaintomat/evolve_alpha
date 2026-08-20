from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Liquidity-normalized turnover to capture true trading pressure
    turnover = panel['turnover'].unstack('secid')
    # VWAP pressure indicator: close vs vwap ratio
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    price_pressure = c / v

    # Interaction: rank correlation of price pressure and turnover over a 20-day window
    # Longer window (20d vs 5d) improves informational persistence
    raw_signal = TS_CORR(RANK(price_pressure), RANK(turnover), 20)

    # Smoothing signal with 20-bar EMA to drastically reduce turnover-related regularizer cost
    # This stabilizes the cross-sectional ranking and improves signal quality
    smoothed_signal = EMA(raw_signal, 20)

    # Final cross-sectional normalization to facilitate stable beta-neutral projection
    return ZSCORE(RANK(smoothed_signal))