from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume for microstructure calculations
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['value'].unstack('secid')

    # 1. Estimate Corwin-Schultz spread (2-day window)
    # Captures microstructure frictions; spread widens when liquidity demand is high
    h2 = h.rolling(2).max()
    l2 = l.rolling(2).min()
    ratio = (np.log(h2 / l2))**2
    spread = (np.sqrt(ratio) / (3 - 2 * np.sqrt(2))) - np.sqrt(ratio / 2)
    spread = spread.clip(0, 1) # Cap spread to avoid data outliers

    # 2. Compute abnormal turnover as a liquidity indicator
    # Normalize turnover to capture deviations from the 60-bar mean
    adv60 = TS_MEAN(v, 60)
    abnormal_turnover = (v / (adv60 + 1e-9)) - 1

    # 3. Parkinson volatility for risk-dampening
    # Shorter 10-day window to capture bursty volatility trends
    park = (np.log(h) - np.log(l))**2
    vol_dampener = EMA(park, 10)

    # 4. Integrate components into a microstructure interaction signal
    # High spreads + abnormal turnover indicates liquidity-constrained price discovery
    # Volatility dampener prevents scaling into high-regime noise
    micro_alpha = (spread * abnormal_turnover) / (vol_dampener + 1e-9)

    # 5. Final ranking with stability smoothing
    # Smoothing with 10-period EMA to reduce signal churn/turnover
    smoothed = EMA(micro_alpha, 10)
    return ZSCORE(RANK(smoothed))