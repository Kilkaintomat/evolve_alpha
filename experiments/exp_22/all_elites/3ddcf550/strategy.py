from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitive market data for cross-sectional processing.
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure anomaly: Price-VWAP deviation scaled by turnover.
    # Captures liquidity-induced price pressure relative to volume discovery.
    liquidity_dev = ((c - vwap) / (vwap + 1e-9)) * turnover

    # 2. Amihud liquidity-divergence: Measures price impact per unit of ruble volume.
    # Identifies institutional microstructure frictions using a 60-day lookback.
    amihud = (ret.abs() / v.replace(0, 1e-9))
    amihud_divergence = amihud - TS_MEAN(amihud, 60)

    # 3. Structural risk control: Parkinson volatility smoothed over 120 days.
    # Provides a stable risk-control baseline compared to shorter-term estimators.
    parkinson = (np.log(h / l.replace(0, 1e-9)) ** 2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (EMA(parkinson, 120) + 1e-9)

    # 4. Composite signal construction: Combine mean-reversion and liquidity features.
    # Negative weighting on liquidity_dev plays the mean-reversion edge.
    raw_signal = (-1.0 * liquidity_dev - 0.5 * amihud_divergence) * vol_dampener

    # 5. Final smoothing: 5-bar DecayLinear to reduce churn and transaction costs.
    # This stabilizes the ranking for the long-only long-short book execution.
    return RANK(DECAYLINEAR(raw_signal, 5))