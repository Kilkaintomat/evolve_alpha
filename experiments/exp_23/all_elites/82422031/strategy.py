from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, SHIFT, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, volume, and macro data for signal construction
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    usd = panel['usdrub'].unstack('secid')

    # Microstructure pressure: Deviation of closing price from VWAP
    # Captures intraday mean-reversion pressure under volume load
    pressure = (close - vwap) / (vwap + 1e-6)

    # Relative Volume: identify abnormal liquidity spikes
    # Normalized by 20-day mean to focus on recent liquidity shocks
    vol_rel = volume / (TS_MEAN(volume, 20) + 1e-6)

    # Combine into a liquidity-weighted pressure signal
    # This highlights trends supported by capital flow
    alpha_raw = pressure * vol_rel

    # Macro-conditioning: Multiply by the 20-day trend of USDRUB
    # This forces the factor to lean into regimes where FX-driven trends dominate
    usd_delta = (usd - SHIFT(usd, 20)) / (SHIFT(usd, 20).abs() + 1e-6)
    
    # Conditioned Alpha: apply macro-bias to the microstructure signal
    conditioned_alpha = alpha_raw * usd_delta

    # Decay smoothing: Reduces signal turnover and noise persistence
    # 20-day window provides a balance between reactivity and stability
    smoothed = DECAYLINEAR(conditioned_alpha, 20)

    # Cross-sectional ranking to ensure stationarity and long-only suitability
    # Returning ranked signal for robust cross-sectional performance
    return RANK(smoothed)