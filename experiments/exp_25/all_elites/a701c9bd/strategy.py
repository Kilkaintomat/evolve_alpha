from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data for factor calculation
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Microstructure: Price divergence relative to VWAP
    # Using Parkinson range as a volatility normalizer for the pressure signal
    # (h-l) + eps ensures no division by zero
    price_range = (h - l) + 1e-9
    price_pressure = (c - vwap) / price_range

    # 2. Lead-lag interaction with market returns
    # Captured using 5-day lagged market return to handle beta-residual predictive power
    lagged_mkt = mkt_ret.shift(5).rolling(10).mean()
    pressure_interaction = price_pressure * lagged_mkt

    # 3. Dual-decay mechanism to manage turnover
    # Fast signal for immediate alpha (5 bars) mixed with slower trend (60 bars)
    # This balances immediate reaction to pressure with structural persistence
    alpha_signal = DECAYLINEAR(pressure_interaction, 5)
    trend_signal = DECAYLINEAR(pressure_interaction, 60)
    smoothed_alpha = 0.4 * alpha_signal + 0.6 * trend_signal

    # 4. Final cross-sectional ranking
    # RANK ensures robust signal weighting in the long-only book, ignoring index scale
    return RANK(smoothed_alpha)