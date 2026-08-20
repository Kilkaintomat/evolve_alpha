from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data for factor calculation
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Microstructure: Normalized price divergence relative to VWAP
    # Using Parkinson range to normalize the signal against intraday volatility
    # This filters noise from the institutional pressure signal
    price_range = (h - l) + 1e-9
    raw_pressure = (c - vwap) / (c + 1e-9)
    vol_norm_pressure = raw_pressure / (price_range / (c + 1e-9))

    # 2. Lead-lag interaction with market returns
    # Using a shorter 3-day window for local market interaction
    # This captures faster market-regime shifts
    lagged_mkt = mkt_ret.shift(1).rolling(3).mean()
    pressure_interaction = vol_norm_pressure * lagged_mkt

    # 3. Persistence Enforcement: Dual-decay mechanism
    # Fast 5-bar decay for alpha, slow 60-bar for trend/persistence
    # This combination stabilizes signal turnover while retaining responsiveness
    fast_comp = DECAYLINEAR(pressure_interaction, 5)
    slow_comp = DECAYLINEAR(pressure_interaction, 60)
    smoothed_alpha = 0.3 * fast_comp + 0.7 * slow_comp

    # 4. Final cross-sectional ranking
    # RANK is robust to outliers and ensures neutral book weighting
    return RANK(smoothed_alpha)