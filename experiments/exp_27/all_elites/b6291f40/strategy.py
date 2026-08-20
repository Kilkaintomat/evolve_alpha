from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract structural pricing, volume, and liquidity data
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    open_p = panel['open'].unstack('secid')

    # 1. Price Pressure: Log deviation of VWAP from close
    # Measures institutional liquidity absorption vs retail market-taking
    price_pressure = np.log(vwap / close)

    # 2. Overnight Gap: Structural inefficiency measure
    # Captures mean reversion tendencies across the market open
    gap = np.log(close / open_p)

    # 3. Abnormal Volume: Liquidity participation intensity
    # Filters signals to high-conviction time regimes
    vol_mean = TS_MEAN(volume, 60)
    abnormal_vol = volume / (vol_mean + 1e-9)

    # 4. Signal Construction: Interaction of pressure, gap, and volume
    # High abnormal volume amplifies the price pressure into a stronger alpha signal
    raw_signal = (price_pressure + gap) * abnormal_vol

    # 5. Temporal Smoothing: Apply DECAYLINEAR to improve information horizon
    # This reduces signal churn (turnover_reg) and stabilizes the B2 book input
    # 20-day window provides a balance between responsiveness and persistence
    smoothed = DECAYLINEAR(raw_signal, 20)

    # 6. Final Ranking: Cross-sectional stability is necessary for beta-neutral projection
    # ZSCORE ensures the distribution remains consistent for the long-short book
    return ZSCORE(RANK(smoothed))