from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, RANK, LOG, TS_MEAN, DECAYLINEAR, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for vectorized operations
    close = panel['close'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # Parkinson Volatility Dampener for regime noise
    parkinson = ((np.log(high) - np.log(low))**2) / (4 * np.log(2))
    vol_dampener = 1.0 / (1.0 + parkinson.rolling(20).mean())

    # Overnight Gap with Volume Conviction
    # Using DECAYLINEAR to give more weight to recent information for better momentum capture
    gap = LOG(open_px / close.shift(1).replace(0, np.nan))
    vol_mean = TS_MEAN(volume, 60)
    gap_conviction = gap * (np.log(volume / (vol_mean + 1e-6) + 1))
    gap_signal = DECAYLINEAR(RANK(gap_conviction * vol_dampener), 120)

    # Microstructure Friction: Amihud Rank (replacing volatile Corwin-Schultz)
    # Amihud is more stable and captures institutional impact costs more reliably
    amihud = (ret.abs() / (value + 1e-9)).rolling(20).mean()
    friction_signal = RANK(amihud)

    # Regime Gate: USDRUB trend as macro filter
    # Normalizes signal strength based on the macro regime environment
    usdrub_trend = (usdrub / usdrub.shift(20)) - 1.0
    regime_filter = 1.0 + RANK(usdrub_trend)

    # Intraday Price Pressure
    pressure = RANK(((close / (vwap + 1e-9)) - 1.0) * vol_dampener)

    # Composite Alpha: Combine gap momentum, friction, and pressure
    # Weights are chosen to balance mean reversion with persistence
    raw_signal = (0.4 * gap_signal) - (0.3 * pressure) + (0.3 * friction_signal)
    final_signal = raw_signal * regime_filter

    # ZSCORE ensures stable, standardized distribution for cross-sectional ranking
    return ZSCORE(final_signal)