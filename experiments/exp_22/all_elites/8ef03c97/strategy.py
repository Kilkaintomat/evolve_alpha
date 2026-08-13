from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_MEAN, DECAYLINEAR, WMA_CN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitive market data for cross-sectional processing.
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-tilt: 60-day USDRUB trend to capture systematic risk regimes.
    # Condition signal strength on FX-regime, preventing complete signal decay during specific periods.
    usd_trend = (usdrub / usdrub.shift(60)) - 1.0
    macro_scalar = np.tanh(usd_trend * 10.0)

    # 2. Microstructure anomaly: Price-VWAP deviation scaled by turnover.
    # Captures liquidity-induced price pressure relative to volume discovery.
    liquidity_dev = ((c - vwap) / (vwap + 1e-9)) * turnover

    # 3. Amihud liquidity-divergence: Measures price impact per unit of ruble volume.
    # Identifies institutional microstructure frictions using a 60-day median-adjusted filter.
    amihud = (ret.abs() / v.replace(0, 1e-9))
    amihud_divergence = amihud - TS_MEAN(amihud, 60)

    # 4. Structural risk control: Parkinson volatility smoothed over 40 days.
    # Using a 40-day window to be more responsive to recent volatility spikes than previous 120-day window.
    parkinson = (np.log(h / l.replace(0, 1e-9)) ** 2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (EMA(parkinson, 40) + 1e-9)

    # 5. Composite signal construction: Combine features and apply macro-tilt.
    # Negative weighting on liquidity_dev plays the mean-reversion edge.
    raw_signal = ((-1.0 * liquidity_dev - 0.5 * amihud_divergence) * vol_dampener) * macro_scalar

    # 6. Final smoothing: WMA_CN(30) to reduce high-frequency rank jitter.
    # Increasing from 5 to 30 bars to improve signal persistence and lower turnover regularizer.
    return RANK(WMA_CN(raw_signal, 30))